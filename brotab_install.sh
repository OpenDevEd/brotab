#!/bin/bash

# BroTab Installation Script
# This script installs BroTab and sets up the browser extensions

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_header() {
    echo -e "\n${BLUE}================================${NC}"
    echo -e "${BLUE} BroTab Installation Script${NC}"
    echo -e "${BLUE}================================${NC}\n"
}

# Check if Python 3 is available
check_python() {
    print_info "Checking Python installation..."
    
    if command -v python3 &> /dev/null; then
        PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
        print_success "Python 3 found: $PYTHON_VERSION"
    else
        print_error "Python 3 is required but not found. Please install Python 3."
        exit 1
    fi
}

# Check if pip is available
check_pip() {
    print_info "Checking pip installation..."
    
    if command -v pip3 &> /dev/null; then
        PIP_VERSION=$(pip3 --version 2>&1 | awk '{print $2}')
        print_success "pip3 found: $PIP_VERSION"
        PIP_CMD="pip3"
    elif command -v pip &> /dev/null; then
        PIP_VERSION=$(pip --version 2>&1 | awk '{print $2}')
        print_success "pip found: $PIP_VERSION"
        PIP_CMD="pip"
    else
        print_error "pip is required but not found. Please install pip."
        exit 1
    fi
}

# Install BroTab
install_brotab() {
    print_info "Installing BroTab..."
    
    # Check if we're in development mode (if setup.py exists)
    if [ -f "setup.py" ]; then
        print_info "Development installation detected. Installing from current directory..."
        $PIP_CMD install -e .
    else
        print_info "Installing BroTab from PyPI..."
        $PIP_CMD install brotab
    fi
    
    print_success "BroTab installed successfully!"
}

# Install mediator
install_mediator() {
    print_info "Installing BroTab mediator..."
    
    if command -v bt &> /dev/null; then
        bt install
        print_success "BroTab mediator installed successfully!"
    else
        print_error "bt command not found. Installation may have failed."
        exit 1
    fi
}

# Check browser extensions
check_extensions() {
    print_info "Checking for browser extensions..."
    
    # Check Chrome/Chromium extension directory
    CHROME_EXTENSIONS_DIR="$HOME/.config/google-chrome/Default/Extensions"
    CHROMIUM_EXTENSIONS_DIR="$HOME/.config/chromium/Default/Extensions"
    
    CHROME_FOUND=false
    if [ -d "$CHROME_EXTENSIONS_DIR" ]; then
        CHROME_FOUND=true
        print_info "Chrome extensions directory found: $CHROME_EXTENSIONS_DIR"
    elif [ -d "$CHROMIUM_EXTENSIONS_DIR" ]; then
        CHROME_FOUND=true
        print_info "Chromium extensions directory found: $CHROMIUM_EXTENSIONS_DIR"
    fi
    
    # Check Firefox extensions directory
    FIREFOX_PROFILE_DIR="$HOME/.mozilla/firefox"
    FIREFOX_FOUND=false
    if [ -d "$FIREFOX_PROFILE_DIR" ]; then
        FIREFOX_FOUND=true
        print_info "Firefox profile directory found: $FIREFOX_PROFILE_DIR"
    fi
    
    if [ "$CHROME_FOUND" = false ] && [ "$FIREFOX_FOUND" = false ]; then
        print_warning "No browser extension directories found. Please install browser extensions manually."
    fi
}

# Show installation instructions
show_instructions() {
    echo -e "\n${GREEN}================================${NC}"
    echo -e "${GREEN} Installation Complete!${NC}"
    echo -e "${GREEN}================================${NC}\n"
    
    print_info "Next steps:"
    echo "1. Install the browser extension:"
    echo "   - Chrome/Chromium: Install from Chrome Web Store or load unpacked extension"
    echo "   - Firefox: Install from Firefox Add-ons or load temporary extension"
    echo ""
    echo "2. Test the installation:"
    echo "   bt version"
    echo "   bt list"
    echo ""
    echo "3. Browser extension locations:"
    if [ -f "brotab/extension/chrome/manifest.json" ]; then
        echo "   - Chrome: $(pwd)/brotab/extension/chrome/"
    fi
    if [ -f "brotab/extension/firefox/manifest.json" ]; then
        echo "   - Firefox: $(pwd)/brotab/extension/firefox/"
    fi
    echo ""
    echo "4. Documentation:"
    echo "   - README: https://github.com/balta2ar/brotab"
    echo "   - Issues: https://github.com/balta2ar/brotab/issues"
    echo ""
    
    # Show current version
    if command -v bt &> /dev/null; then
        echo "5. Installed version:"
        bt version
    fi
}

# Main installation function
main() {
    print_header
    
    # Parse command line arguments
    SKIP_MEDIATOR=false
    DEVELOPMENT=false
    
    while [[ $# -gt 0 ]]; do
        case $1 in
            --skip-mediator)
                SKIP_MEDIATOR=true
                shift
                ;;
            --dev|--development)
                DEVELOPMENT=true
                shift
                ;;
            -h|--help)
                cat << EOF
BroTab Installation Script
==========================

DESCRIPTION:
    This script provides a complete automated installation of BroTab, a command-line
    tool for controlling browser tabs from the terminal. It handles package installation,
    dependency validation, native messaging configuration, and provides comprehensive
    setup guidance.

USAGE:
    $0 [OPTIONS]

OPTIONS:
    --skip-mediator
        Skip the installation of native messaging configuration. Use this if you want
        to install only the Python package without setting up browser communication.
        You can run 'bt install' manually later to configure native messaging.

    --dev, --development
        Install BroTab in development mode from the current directory instead of from
        PyPI. This is useful for developers who want to install from a local git clone.
        Uses 'pip install -e .' for editable installation.

    -h, --help
        Show this detailed help message and exit.

WHAT THIS SCRIPT DOES:
    1. System Validation:
       - Checks for Python 3 installation and reports version
       - Validates pip/pip3 availability and reports version
       - Provides clear error messages if requirements are missing

    2. Package Installation:
       - Installs BroTab Python package via pip
       - Handles both PyPI and development installations
       - Manages dependencies automatically

    3. Native Messaging Setup (unless --skip-mediator):
       - Configures browser communication via 'bt install'
       - Sets up native messaging manifests for:
         * Firefox (~/.mozilla/native-messaging-hosts/)
         * Chrome (~/.config/google-chrome/NativeMessagingHosts/)
         * Chromium (~/.config/chromium/NativeMessagingHosts/)
         * Brave (~/.config/BraveSoftware/Brave-Browser/NativeMessagingHosts/)

    4. Browser Extension Detection:
       - Scans for existing browser extension directories
       - Reports found Chrome/Chromium and Firefox installations
       - Provides guidance for extension installation

    5. Post-Installation Guidance:
       - Shows current version information
       - Provides step-by-step next steps
       - Lists browser extension installation paths
       - Offers troubleshooting resources

EXAMPLES:
    # Standard installation (recommended for most users)
    $0

    # Development installation from git clone
    git clone https://github.com/balta2ar/brotab.git
    cd brotab
    $0 --dev

    # Package-only installation (manual mediator setup later)
    $0 --skip-mediator

    # Remote installation via curl
    curl -sSL https://raw.githubusercontent.com/balta2ar/brotab/master/brotab_install.sh | bash

REQUIREMENTS:
    - Python 3.6 or higher
    - pip (Python package manager)
    - Internet connection for PyPI installation
    - Browser(s) for extension installation:
      * Chrome/Chromium with developer mode enabled
      * Firefox with developer mode enabled

BROWSER EXTENSION INSTALLATION:
    After running this script, you need to manually install browser extensions:

    Chrome/Chromium:
    1. Open chrome://extensions/
    2. Enable "Developer mode" (toggle in top-right)
    3. Click "Load unpacked"
    4. Select the Chrome extension directory shown in script output

    Firefox:
    1. Open about:debugging
    2. Click "This Firefox"
    3. Click "Load Temporary Add-on"
    4. Select manifest.json from Firefox extension directory shown in script output

TROUBLESHOOTING:
    - If 'bt' command not found: Check if ~/.local/bin is in your PATH
    - If mediator connection fails: Restart browser after installation
    - If extension won't load: Check browser console for error messages
    - For more help: https://github.com/balta2ar/brotab/issues

VERSION INFORMATION:
    This script installs the latest version of BroTab. After installation,
    run 'bt version' to see both tool and extension versions.

EOF
                exit 0
                ;;
            *)
                print_error "Unknown option: $1"
                echo "Use --help for usage information."
                exit 1
                ;;
        esac
    done
    
    # Run installation steps
    check_python
    check_pip
    install_brotab
    
    if [ "$SKIP_MEDIATOR" = false ]; then
        install_mediator
    else
        print_warning "Skipping mediator installation as requested"
    fi
    
    check_extensions
    show_instructions
    
    print_success "BroTab installation completed successfully!"
}

# Run main function with all arguments
main "$@"
