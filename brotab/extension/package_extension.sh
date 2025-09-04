#!/bin/bash

# Brotab Extension Packaging Script
# This script creates distribution packages for the Brotab Chrome extension

cd brotab/extension/

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
EXTENSION_DIR="chrome"
DIST_DIR="dist"
VERSION=$(grep -o '"version": "[^"]*"' ${EXTENSION_DIR}/manifest.json | cut -d'"' -f4)
PACKAGE_NAME="brotab-extension-v${VERSION}"

echo -e "${BLUE}🚀 Brotab Extension Packaging Script${NC}"
echo -e "${BLUE}====================================${NC}"
echo -e "Version: ${GREEN}${VERSION}${NC}"
echo -e "Extension directory: ${GREEN}${EXTENSION_DIR}${NC}"
echo -e "Distribution directory: ${GREEN}${DIST_DIR}${NC}"
echo ""

# Function to print status
print_status() {
    if [ $2 -eq 0 ]; then
        echo -e "${GREEN}✅ $1${NC}"
    else
        echo -e "${RED}❌ $1${NC}"
        exit 1
    fi
}

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check prerequisites
echo -e "${YELLOW}🔍 Checking prerequisites...${NC}"

if [ ! -d "${EXTENSION_DIR}" ]; then
    print_status "Extension directory '${EXTENSION_DIR}' not found" 1
fi

if [ ! -f "${EXTENSION_DIR}/manifest.json" ]; then
    print_status "manifest.json not found in ${EXTENSION_DIR}" 1
fi

if ! command_exists zip; then
    print_status "zip command not found. Please install zip." 1
fi

print_status "Prerequisites check passed" 0

# Clean previous builds
echo -e "${YELLOW}🧹 Cleaning previous builds...${NC}"
rm -rf "${DIST_DIR}"
mkdir -p "${DIST_DIR}"
print_status "Cleanup completed" 0

# Create ZIP package
echo -e "${YELLOW}📦 Creating ZIP package...${NC}"
ZIP_FILE="${DIST_DIR}/${PACKAGE_NAME}.zip"
zip -r "${ZIP_FILE}" "${EXTENSION_DIR}/" -x "*.DS_Store" "*.git*" "*.swp" "*.tmp"
print_status "ZIP package created: ${ZIP_FILE}" 0

# Try to create CRX package
echo -e "${YELLOW}🔐 Creating CRX package...${NC}"

# Check for Chrome/Chromium
CHROME_CMD=""
if command_exists google-chrome; then
    CHROME_CMD="google-chrome"
elif command_exists chromium-browser; then
    CHROME_CMD="chromium-browser"
elif command_exists chromium; then
    CHROME_CMD="chromium"
else
    echo -e "${YELLOW}⚠️  Chrome/Chromium not found. Skipping CRX creation.${NC}"
    echo -e "${YELLOW}   Install Chrome or Chromium to create CRX packages.${NC}"
fi

if [ -n "${CHROME_CMD}" ]; then
    # Check if we have a private key
    if [ -f "chrome.pem" ]; then
        echo -e "${BLUE}   Using existing private key: chrome.pem${NC}"
        KEY_FILE="chrome.pem"
    else
        echo -e "${BLUE}   No private key found. Creating new one...${NC}"
        KEY_FILE="chrome.pem"
        # Create a dummy key file (Chrome will generate one if it doesn't exist)
        touch "${KEY_FILE}"
    fi
    
    # Create CRX package
    CRX_FILE="${DIST_DIR}/chrome.crx"
    if ${CHROME_CMD} --pack-extension="${EXTENSION_DIR}" --pack-extension-key="${KEY_FILE}" 2>/dev/null; then
        if [ -f "chrome.crx" ]; then
            mv "chrome.crx" "${CRX_FILE}"
            if [ -f "chrome.pem" ]; then
                cp "chrome.pem" "${DIST_DIR}/"
            fi
            print_status "CRX package created: ${CRX_FILE}" 0
        else
            echo -e "${YELLOW}⚠️  CRX creation failed. Chrome may not be available in headless mode.${NC}"
        fi
    else
        echo -e "${YELLOW}⚠️  CRX creation failed. Chrome may not be available in headless mode.${NC}"
    fi
fi

# Create README
echo -e "${YELLOW}📝 Creating README...${NC}"
cat > "${DIST_DIR}/README.md" << EOF
# Brotab Extension v${VERSION}

## Installation

### Method 1: Load Unpacked (Recommended)
1. Download and extract the \`${PACKAGE_NAME}.zip\` file
2. Open Chrome and go to \`chrome://extensions/\`
3. Enable 'Developer mode' (toggle in top-right corner)
4. Click 'Load unpacked' and select the \`chrome/\` folder from the extracted files

### Method 2: Install CRX (Advanced)
1. Download the \`chrome.crx\` file
2. Drag and drop it onto the \`chrome://extensions/\` page
3. Click 'Add extension' when prompted

## Features
- **Tab Management**: Control browser tabs from command line
- **Screenshot**: Capture screenshots of visible tabs (new in v1.5.0)
- **Tab Groups**: Support for Chrome tab groups (Chrome 89+)
- **Native Messaging**: Seamless integration with Brotab CLI
- **Manifest V3**: Latest Chrome extension standard

## Requirements
- Chrome/Chromium browser (version 88+)
- Brotab CLI tool installed (\`pip install brotab\`)
- Native messaging host configured (\`bt install\`)

## Usage
After installation, use the Brotab CLI to control your browser:
\`\`\`bash
bt list          # List all tabs
bt activate <id> # Activate a tab
bt screenshot    # Take screenshot of active tab
bt close <id>    # Close a tab
\`\`\`

## Troubleshooting
- If the extension doesn't load, check Chrome's extension console for errors
- Ensure you have the latest version of Chrome/Chromium
- Make sure the Brotab CLI is properly installed and configured

## Support
- GitHub: https://github.com/balta2ar/brotab
- Issues: https://github.com/balta2ar/brotab/issues
EOF

print_status "README created: ${DIST_DIR}/README.md" 0

# Create installation script
echo -e "${YELLOW}🔧 Creating installation script...${NC}"
cat > "${DIST_DIR}/install.sh" << 'EOF'
#!/bin/bash

# Brotab Extension Installation Script

set -e

echo "🚀 Installing Brotab Extension..."

# Check if Chrome is available
if ! command -v google-chrome >/dev/null 2>&1 && ! command -v chromium-browser >/dev/null 2>&1; then
    echo "❌ Chrome or Chromium not found. Please install Chrome/Chromium first."
    exit 1
fi

# Check if extension directory exists
if [ ! -d "chrome" ]; then
    echo "❌ Extension directory 'chrome' not found."
    echo "   Please extract the ZIP file first."
    exit 1
fi

echo "✅ Extension files found"
echo "📋 Manual installation required:"
echo ""
echo "1. Open Chrome and go to chrome://extensions/"
echo "2. Enable 'Developer mode' (toggle in top-right corner)"
echo "3. Click 'Load unpacked'"
echo "4. Select the 'chrome' folder from this directory"
echo ""
echo "🎉 Extension should now be installed!"
echo ""
echo "Next steps:"
echo "- Install Brotab CLI: pip install brotab"
echo "- Configure native messaging: bt install"
echo "- Test with: bt list"
EOF

chmod +x "${DIST_DIR}/install.sh"
print_status "Installation script created: ${DIST_DIR}/install.sh" 0

# Display results
echo ""
echo -e "${GREEN}🎉 Packaging completed successfully!${NC}"
echo -e "${GREEN}====================================${NC}"
echo ""
echo -e "${BLUE}📁 Distribution files created:${NC}"
ls -la "${DIST_DIR}/"
echo ""

# Calculate file sizes
if [ -f "${ZIP_FILE}" ]; then
    ZIP_SIZE=$(du -h "${ZIP_FILE}" | cut -f1)
    echo -e "${GREEN}📦 ZIP package: ${ZIP_SIZE}${NC}"
fi

if [ -f "${DIST_DIR}/chrome.crx" ]; then
    CRX_SIZE=$(du -h "${DIST_DIR}/chrome.crx" | cut -f1)
    echo -e "${GREEN}🔐 CRX package: ${CRX_SIZE}${NC}"
fi

echo ""
echo -e "${BLUE}📋 Distribution options:${NC}"
echo -e "  • ${GREEN}GitHub Releases${NC}: Upload the ZIP file"
echo -e "  • ${GREEN}Chrome Web Store${NC}: Use CRX and PEM files"
echo -e "  • ${GREEN}Direct Distribution${NC}: Share ZIP with README"
echo ""
echo -e "${YELLOW}💡 Tip: The ZIP file is the most user-friendly option for distribution.${NC}"

open dist
