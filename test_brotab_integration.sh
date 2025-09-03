#!/bin/bash

# Test script for BroTab tab groups integration
# This script tests the integration between the Chrome extension and BroTab CLI

echo "🧪 Testing BroTab Tab Groups Integration"
echo "======================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    if [ $2 -eq 0 ]; then
        echo -e "${GREEN}✅ $1${NC}"
    else
        echo -e "${RED}❌ $1${NC}"
    fi
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

# Check if we're in the right directory
if [ ! -f "brotab/extension/chrome/manifest.json" ]; then
    echo -e "${RED}❌ Error: Please run this script from the brotab project root directory${NC}"
    exit 1
fi

echo "📁 Working directory: $(pwd)"

# Test 1: Check if manifest.json has tabGroups permission
echo -e "\n🔍 Test 1: Checking manifest.json for tabGroups permission"
if grep -q '"tabGroups"' brotab/extension/chrome/manifest.json; then
    print_status "tabGroups permission found in manifest.json" 0
else
    print_status "tabGroups permission missing from manifest.json" 1
fi

# Test 2: Check if background.js has tab groups functions
echo -e "\n🔍 Test 2: Checking background.js for tab groups functions"
functions_found=0
functions_total=0

functions=("listTabGroups" "queryTabGroups" "createTabGroup" "updateTabGroup" "ungroupTabs" "moveTabGroup")

for func in "${functions[@]}"; do
    if grep -q "function $func" brotab/extension/chrome/background.js; then
        echo -e "  ${GREEN}✅ Found function: $func${NC}"
        ((functions_found++))
    else
        echo -e "  ${RED}❌ Missing function: $func${NC}"
    fi
    ((functions_total++))
done

if [ $functions_found -eq $functions_total ]; then
    print_status "All tab groups functions found in background.js" 0
else
    print_status "Some tab groups functions missing from background.js" 1
fi

# Test 3: Check if message handlers are present
echo -e "\n🔍 Test 3: Checking for message handlers"
handlers_found=0
handlers_total=0

handlers=("list_tab_groups" "query_tab_groups" "create_tab_group" "update_tab_group" "ungroup_tabs" "move_tab_group")

for handler in "${handlers[@]}"; do
    if grep -q "command\['name'\] == '$handler'" brotab/extension/chrome/background.js; then
        echo -e "  ${GREEN}✅ Found handler: $handler${NC}"
        ((handlers_found++))
    else
        echo -e "  ${RED}❌ Missing handler: $handler${NC}"
    fi
    ((handlers_total++))
done

if [ $handlers_found -eq $handlers_total ]; then
    print_status "All message handlers found in background.js" 0
else
    print_status "Some message handlers missing from background.js" 1
fi

# Test 4: Check if tab listing includes group information
echo -e "\n🔍 Test 4: Checking tab listing for group information"
if grep -q "GROUP:" brotab/extension/chrome/background.js; then
    print_status "Tab listing includes group information" 0
else
    print_status "Tab listing missing group information" 1
fi

# Test 5: Check for chrome.tabGroups API usage
echo -e "\n🔍 Test 5: Checking for chrome.tabGroups API usage"
if grep -q "chrome.tabGroups" brotab/extension/chrome/background.js; then
    print_status "chrome.tabGroups API is being used" 0
else
    print_status "chrome.tabGroups API not found" 1
fi

# Test 6: Check if extension can be loaded (syntax check)
echo -e "\n🔍 Test 6: Checking extension syntax"
if node -c brotab/extension/chrome/background.js 2>/dev/null; then
    print_status "background.js syntax is valid" 0
else
    print_status "background.js has syntax errors" 1
fi

# Test 7: Check if manifest.json is valid JSON
echo -e "\n🔍 Test 7: Checking manifest.json syntax"
if python3 -m json.tool brotab/extension/chrome/manifest.json >/dev/null 2>&1; then
    print_status "manifest.json is valid JSON" 0
else
    print_status "manifest.json has syntax errors" 1
fi

# Summary
echo -e "\n📊 Integration Test Summary"
echo "=========================="

total_tests=7
passed_tests=0

# Count passed tests (this is a simplified version - in reality you'd track each test result)
if grep -q '"tabGroups"' brotab/extension/chrome/manifest.json; then ((passed_tests++)); fi
if [ $functions_found -eq $functions_total ]; then ((passed_tests++)); fi
if [ $handlers_found -eq $handlers_total ]; then ((passed_tests++)); fi
if grep -q "GROUP:" brotab/extension/chrome/background.js; then ((passed_tests++)); fi
if grep -q "chrome.tabGroups" brotab/extension/chrome/background.js; then ((passed_tests++)); fi
if node -c brotab/extension/chrome/background.js 2>/dev/null; then ((passed_tests++)); fi
if python3 -m json.tool brotab/extension/chrome/manifest.json >/dev/null 2>&1; then ((passed_tests++)); fi

echo -e "✅ Passed: $passed_tests/$total_tests"
echo -e "📈 Success Rate: $(( (passed_tests * 100) / total_tests ))%"

if [ $passed_tests -eq $total_tests ]; then
    echo -e "\n🎉 All integration tests passed! The tab groups implementation is ready for testing."
    echo -e "\n📋 Next steps:"
    echo -e "  1. Load the extension in Chrome (chrome://extensions/)"
    echo -e "  2. Create some tab groups in Chrome"
    echo -e "  3. Run 'bt list' to see group information"
    echo -e "  4. Test the automated test script: node test_tab_groups_automated.js"
else
    echo -e "\n⚠️  Some integration tests failed. Please check the errors above."
fi

echo -e "\n🏁 Integration test completed."
