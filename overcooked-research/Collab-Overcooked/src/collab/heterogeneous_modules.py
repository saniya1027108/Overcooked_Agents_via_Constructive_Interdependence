"""
Heterogeneous Modules with Log Probability and Attention Tracking
Extends the base Module class to capture detailed generation statistics
"""

import openai
from openai import OpenAI
from rich import print as rprint
import time
import numpy as np
import torch
from typing import Union, Dict, List, Tuple, Optional
import tiktoken
from transformers import AutoTokenizer, AutoModelForCausalLM
import os
import json

cwd = os.getcwd()

# Extended statistics dictionaries for heterogeneous agents
statistics_dict_heterogeneous = {
    "total_timestamp": [],
    "total_order_finished": [],
    "total_score": 0,
    "total_action_list": [[], []],
    "content": [],
    "agent_models": {},  # Track which model each agent uses
}

# Extended turn statistics with probability and attention tracking
turn_statistics_dict_heterogeneous = {
    "timestamp": 0,
    "order_list": [],
    "actions": [],
    "map": "",
    "statistical_data": {
        "score": 0,
        "communication": [
            {"call": 0, "turn": [], "token": [], "log_probs": [], "attention_weights": []},
            {"call": 0, "turn": [], "token": [], "log_probs": [], "attention_weights": []},
        ],
        "error": [
            {
                "format_error": {"error_num": 0, "error_message": []},
                "validator_error": {"error_num": 0, "error_message": []},
            },
            {
                "format_error": {"error_num": 0, "error_message": []},
                "validator_error": {"error_num": 0, "error_message": []},
            },
        ],
        "error_correction": [
            {
                "format_correction": {"correction_num": 0, "correction_tokens": []},
                "validator_correction": {
                    "correction_num": 0,
                    "reflection_obtain": [],
                    "correction_tokens": [],
                },
            },
            {
                "format_correction": {"correction_num": 0, "correction_tokens": []},
                "validator_correction": {
                    "correction_num": 0,
                    "reflection_obtain": [],
                    "correction_tokens": [],
                },
            },
        ],
    },
    "content": {
        "observation": [[], []],
        "reflection": [[], []],
        "content": [[], []],
        "action_list": [[], []],
        "original_log": "",
        "generation_details": [[], []],  # Store per-turn generation details
    },
}


class HeterogeneousModule:
    """
    Enhanced module for heterogeneous LLM agents with probability and attention tracking.
    Supports local open-source models via vLLM or HuggingFace Transformers.
    """

    def __init__(
        self,
        role_messages: List[Dict],
        model: str = "Qwen2.5-7B-Instruct",
        model_dirname: str = "~/",
        local_server_api: str = "http://localhost:8000/v1",
        retrival_method: str = "recent_k",
        K: int = 3,
        track_probabilities: bool = True,
        track_attention: bool = True,
        use_vllm: bool = True,  # Use vLLM server vs local HF model
    ):
        self.model = model
        self.model_dirname = model_dirname
        self.local_server_api = local_server_api
        self.retrival_method = retrival_method
        self.K = K
        self.track_probabilities = track_probabilities
        self.track_attention = track_attention
        self.use_vllm = use_vllm

        self.instruction_head_list = role_messages
        self.dialog_history_list = []
        self.dialog_history_list_storage = []
        self.current_user_message = None
        self.cache_list = None
        self.current_timestep = None
        
        # Model-specific setup
        self.tokenizer = None
        self.model_object = None
        
        # Initialize model based on type
        if not self.use_vllm:
            self._load_local_model()

    def _load_local_model(self):
        """Load model locally using HuggingFace Transformers (for attention tracking)"""
        model_path = os.path.join(self.model_dirname, self.model)
        
        print(f"Loading {self.model} from {model_path}...")
        
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        self.model_object = AutoModelForCausalLM.from_pretrained(
            model_path,
            torch_dtype=torch.float16,
            device_map="auto",
            output_attentions=self.track_attention,
        )
        
        print(f"Model {self.model} loaded successfully!")

    def add_msg_to_dialog_history(self, message: dict):
        self.dialog_history_list.append(message)

    def get_cache(self) -> list:
        if self.retrival_method == "recent_k":
            if self.K > 0:
                return self.dialog_history_list[-self.K:]
            else:
                return []
        return []

    def query_messages(self, rethink=False) -> list:
        system_message = [{
            "role": "system",
            "content": "You are an intelligent agent planner. Generate output and plans in the specified format according to game rules and environmental status."
        }]
        query = system_message + [{
            "role": "user",
            "content": self.instruction_head_list[0]["content"] + "<input>\n" + self.current_user_message["content"]
        }]
        return query

    def query_with_vllm(
        self,
        messages: List[Dict],
        temperature: float = 0.7,
        max_tokens: int = 512,
    ) -> Tuple[str, Dict]:
        """
        Query vLLM server with log probability tracking.
        vLLM API supports logprobs parameter.
        """
        client = OpenAI(api_key="token-abc123", base_url=self.local_server_api)
        
        # Request with logprobs enabled
        response = client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            logprobs=True,  # Enable log probabilities
            top_logprobs=5,  # Get top 5 token probabilities
        )
        
        # Extract response content
        content = response.choices[0].message.content
        
        # Extract log probabilities
        generation_details = {
            "content": content,
            "log_probs": [],
            "attention_weights": None,  # vLLM doesn't return attention weights via API
            "finish_reason": response.choices[0].finish_reason,
        }
        
        # Parse logprobs if available
        if hasattr(response.choices[0], 'logprobs') and response.choices[0].logprobs:
            logprobs_data = response.choices[0].logprobs
            if logprobs_data.content:
                for token_logprob in logprobs_data.content:
                    generation_details["log_probs"].append({
                        "token": token_logprob.token,
                        "logprob": token_logprob.logprob,
                        "top_logprobs": [
                            {"token": tp.token, "logprob": tp.logprob}
                            for tp in token_logprob.top_logprobs
                        ] if token_logprob.top_logprobs else []
                    })
        
        return content, generation_details

    def query_with_local_model(
        self,
        messages: List[Dict],
        temperature: float = 0.7,
        max_tokens: int = 512,
    ) -> Tuple[str, Dict]:
        """
        Query local HuggingFace model with full probability and attention tracking.
        """
        # Format messages into prompt
        prompt = self._format_messages_to_prompt(messages)
        
        # Tokenize
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model_object.device)
        
        # Generate with attention tracking
        with torch.no_grad():
            outputs = self.model_object.generate(
                **inputs,
                max_new_tokens=max_tokens,
                temperature=temperature,
                return_dict_in_generate=True,
                output_scores=True,
                output_attentions=self.track_attention,
            )
        
        # Decode generated text
        generated_ids = outputs.sequences[0][inputs.input_ids.shape[1]:]
        generated_text = self.tokenizer.decode(generated_ids, skip_special_tokens=True)
        
        # Extract log probabilities
        log_probs = []
        if hasattr(outputs, 'scores') and outputs.scores:
            for idx, score in enumerate(outputs.scores):
                token_id = generated_ids[idx].item()
                token_str = self.tokenizer.decode([token_id])
                
                # Get probabilities (softmax of scores)
                probs = torch.softmax(score[0], dim=-1)
                log_prob = torch.log(probs[token_id]).item()
                
                # Get top 5 alternatives
                top_probs, top_indices = torch.topk(probs, k=5)
                top_tokens = [
                    {"token": self.tokenizer.decode([idx.item()]), "logprob": torch.log(prob).item()}
                    for prob, idx in zip(top_probs, top_indices)
                ]
                
                log_probs.append({
                    "token": token_str,
                    "logprob": log_prob,
                    "top_logprobs": top_tokens
                })
        
        # Extract attention weights (averaged across layers and heads)
        attention_summary = None
        if self.track_attention and hasattr(outputs, 'attentions') and outputs.attentions:
            # Average attention across all layers and heads for each token
            # Format: [num_generated_tokens, seq_length]
            attention_summary = []
            for attn_tuple in outputs.attentions:  # One tuple per generated token
                # attn_tuple contains attention for all layers
                # Shape: (num_layers, batch, num_heads, 1, seq_len)
                layer_attentions = torch.stack(attn_tuple)  # Stack layers
                # Average across layers and heads
                avg_attn = layer_attentions.mean(dim=[0, 2]).squeeze().cpu().numpy()
                attention_summary.append(avg_attn.tolist())
        
        generation_details = {
            "content": generated_text,
            "log_probs": log_probs,
            "attention_weights": attention_summary,
            "finish_reason": "stop",
        }
        
        return generated_text, generation_details

    def _format_messages_to_prompt(self, messages: List[Dict]) -> str:
        """Format messages for different model families"""
        prompt = ""
        
        for msg in messages:
            role = msg["role"]
            content = msg["content"]
            
            if "qwen" in self.model.lower():
                # Qwen format
                if role == "system":
                    prompt += f"<|im_start|>system\n{content}<|im_end|>\n"
                elif role == "user":
                    prompt += f"<|im_start|>user\n{content}<|im_end|>\n"
                elif role == "assistant":
                    prompt += f"<|im_start|>assistant\n{content}<|im_end|>\n"
                    
            elif "gemma" in self.model.lower():
                # Gemma format
                if role == "system":
                    prompt += f"<start_of_turn>system\n{content}<end_of_turn>\n"
                elif role == "user":
                    prompt += f"<start_of_turn>user\n{content}<end_of_turn>\n"
                elif role == "assistant":
                    prompt += f"<start_of_turn>model\n{content}<end_of_turn>\n"
                    
            elif "llama" in self.model.lower():
                # Llama format
                if role == "system":
                    prompt += f"<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\n{content}<|eot_id|>"
                elif role == "user":
                    prompt += f"<|start_header_id|>user<|end_header_id|>\n\n{content}<|eot_id|>"
                elif role == "assistant":
                    prompt += f"<|start_header_id|>assistant<|end_header_id|>\n\n{content}<|eot_id|>"
        
        # Add final assistant prompt
        if "qwen" in self.model.lower():
            prompt += "<|im_start|>assistant\n"
        elif "gemma" in self.model.lower():
            prompt += "<start_of_turn>model\n"
        elif "llama" in self.model.lower():
            prompt += "<|start_header_id|>assistant<|end_header_id|>\n\n"
        
        return prompt

    def query(
        self,
        key: str = None,
        proxy: str = None,
        stop: str = None,
        temperature: float = 0.7,
        debug_mode: str = "Y",
        trace: bool = True,
        rethink: bool = False,
        map: str = "",
    ) -> Tuple[str, int, Optional[Dict]]:
        """
        Main query method with automatic probability/attention tracking.
        Returns: (response_text, token_count, generation_details)
        """
        messages = self.query_messages(rethink)
        self.cache_list = self.get_cache()

        if not trace and not rethink:
            messages[-1]["content"] += " Based on the failure explanation and scene description, analyze and plan again."

        generation_details = None
        retry_count = 0
        
        while retry_count <= 3:
            try:
                if self.use_vllm:
                    # Use vLLM server
                    response_text, generation_details = self.query_with_vllm(
                        messages, temperature=temperature
                    )
                else:
                    # Use local model
                    response_text, generation_details = self.query_with_local_model(
                        messages, temperature=temperature
                    )
                
                # Count tokens
                if self.tokenizer:
                    tokens = self.tokenizer.encode(response_text)
                    token_count = len(tokens)
                else:
                    # Estimate token count
                    token_count = len(response_text.split())
                
                return response_text, token_count, generation_details
                
            except Exception as e:
                retry_count += 1
                rprint(f"[red][ERROR][/red]: {e}")
                time.sleep(2)
        
        # Failed after retries
        return "", 0, None

    def reset(self):
        self.dialog_history_list = []
        self.dialog_history_list_storage = []
