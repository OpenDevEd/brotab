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
                echo "Usage: $0 [OPTIONS]"
                echo ""
                echo "Options:"
                echo "  --skip-mediator    Skip mediator installation"
                echo "  --dev, --development  Development installation (install from current directory)"
                echo "  -h, --help        Show this help message"
                echo ""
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
