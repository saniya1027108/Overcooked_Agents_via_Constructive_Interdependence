#!/bin/bash

# Prepare files for Google Colab upload
# This script creates a minimal ZIP file with only necessary files

echo "========================================="
echo "Preparing Files for Google Colab"
echo "========================================="

# Check if we're in the right directory
if [ ! -d "src" ]; then
    echo "Error: Must run from Collab-Overcooked directory"
    exit 1
fi

# Create temporary directory
TEMP_DIR="collab_upload_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$TEMP_DIR"

echo "Creating file structure..."

# Copy necessary files
mkdir -p "$TEMP_DIR/src/collab"

# Main scripts
cp src/heterogeneous_main.py "$TEMP_DIR/src/" 2>/dev/null || echo "  - heterogeneous_main.py not found (will need to be created)"
cp src/heterogeneous_utils.py "$TEMP_DIR/src/" 2>/dev/null || echo "  - heterogeneous_utils.py not found (will need to be created)"
cp src/run_heterogeneous_experiments.py "$TEMP_DIR/src/" 2>/dev/null || echo "  - run_heterogeneous_experiments.py not found (will need to be created)"
cp src/analyze_probabilities.py "$TEMP_DIR/src/" 2>/dev/null || echo "  - analyze_probabilities.py not found (will need to be created)"

# Utility files
cp src/utils.py "$TEMP_DIR/src/" 2>/dev/null
cp src/time_step.py "$TEMP_DIR/src/" 2>/dev/null
cp src/service.py "$TEMP_DIR/src/" 2>/dev/null

# Collab modules
cp src/collab/heterogeneous_modules.py "$TEMP_DIR/src/collab/" 2>/dev/null || echo "  - heterogeneous_modules.py not found (will need to be created)"
cp src/collab/collab.py "$TEMP_DIR/src/collab/" 2>/dev/null
cp src/collab/modules.py "$TEMP_DIR/src/collab/" 2>/dev/null
cp src/collab/utils.py "$TEMP_DIR/src/collab/" 2>/dev/null
cp src/collab/web_util.py "$TEMP_DIR/src/collab/" 2>/dev/null

# Prompts directory (needed for recipes)
if [ -d "prompts" ]; then
    cp -r prompts "$TEMP_DIR/"
    echo "  ✓ Copied prompts/"
else
    echo "  ⚠ prompts/ directory not found"
fi

# Copy notebook
cp Heterogeneous_Experiments_Colab.ipynb "$TEMP_DIR/" 2>/dev/null || echo "  ⚠ Notebook not found"

# Copy documentation
cp COLAB_GUIDE.md "$TEMP_DIR/" 2>/dev/null
cp QUICK_START.md "$TEMP_DIR/" 2>/dev/null

# Create README for the upload package
cat > "$TEMP_DIR/README_UPLOAD.txt" << 'EOF'
# Colab Upload Package

This package contains the minimal files needed to run heterogeneous
LLM experiments on Google Colab.

## Files Included:

- Heterogeneous_Experiments_Colab.ipynb : Main Colab notebook
- src/ : Python source files
- prompts/ : Recipe and prompt templates
- COLAB_GUIDE.md : Detailed setup instructions

## Quick Start:

1. Upload this entire folder to Google Colab
2. Open Heterogeneous_Experiments_Colab.ipynb
3. Follow the notebook instructions
4. Set runtime to GPU (T4)
5. Run all cells

See COLAB_GUIDE.md for detailed instructions.
EOF

echo ""
echo "Creating ZIP file..."

# Create ZIP
ZIP_NAME="collab_overcooked_$(date +%Y%m%d_%H%M%S).zip"
cd "$TEMP_DIR"
zip -r "../$ZIP_NAME" . > /dev/null 2>&1
cd ..

# Get file size
SIZE=$(du -h "$ZIP_NAME" | cut -f1)

echo ""
echo "========================================="
echo "✓ Package Ready!"
echo "========================================="
echo ""
echo "Created: $ZIP_NAME"
echo "Size: $SIZE"
echo ""
echo "Next steps:"
echo "1. Go to https://colab.research.google.com"
echo "2. Upload this ZIP file"
echo "3. Extract: !unzip $ZIP_NAME"
echo "4. Open: Heterogeneous_Experiments_Colab.ipynb"
echo "5. Set runtime to GPU (T4)"
echo "6. Run cells in order"
echo ""
echo "See COLAB_GUIDE.md in the ZIP for details."
echo ""

# Clean up temp directory
rm -rf "$TEMP_DIR"

echo "Temporary files cleaned up."
echo "========================================="
