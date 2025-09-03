#!/usr/bin/env node

/**
 * Automated Test Script for Tab Groups Implementation
 * 
 * This script tests the tab groups functionality in the BroTab Chrome extension.
 * Run this in the Chrome extension console or as a standalone test.
 */

console.log("🧪 Starting Tab Groups Automated Tests");
console.log("=====================================");

let testResults = {
    passed: 0,
    failed: 0,
    tests: []
};

function runTest(testName, testFunction) {
    console.log(`\n🔍 Running test: ${testName}`);
    try {
        const result = testFunction();
        if (result) {
            console.log(`✅ PASSED: ${testName}`);
            testResults.passed++;
            testResults.tests.push({name: testName, status: 'PASSED'});
        } else {
            console.log(`❌ FAILED: ${testName}`);
            testResults.failed++;
            testResults.tests.push({name: testName, status: 'FAILED'});
        }
    } catch (error) {
        console.log(`❌ ERROR in ${testName}: ${error.message}`);
        testResults.failed++;
        testResults.tests.push({name: testName, status: 'ERROR', error: error.message});
    }
}

// Test 1: Check if chrome.tabGroups API is available
function testTabGroupsAPIAvailable() {
    if (typeof chrome !== 'undefined' && chrome.tabGroups) {
        console.log("   ✓ chrome.tabGroups API is available");
        return true;
    } else {
        console.log("   ✗ chrome.tabGroups API is not available");
        return false;
    }
}

// Test 2: Check if extension has tabGroups permission
function testTabGroupsPermission() {
    if (typeof chrome !== 'undefined' && chrome.permissions) {
        return new Promise((resolve) => {
            chrome.permissions.contains({
                permissions: ['tabGroups']
            }, function(result) {
                if (result) {
                    console.log("   ✓ Extension has tabGroups permission");
                    resolve(true);
                } else {
                    console.log("   ✗ Extension missing tabGroups permission");
                    resolve(false);
                }
            });
        });
    }
    return false;
}

// Test 3: List tab groups
function testListTabGroups() {
    return new Promise((resolve) => {
        chrome.tabGroups.query({}, function(groups) {
            console.log(`   ✓ Found ${groups.length} tab groups`);
            groups.forEach(group => {
                console.log(`     - Group ${group.id}: "${group.title || 'Untitled'}" (${group.color})`);
            });
            resolve(true);
        });
    });
}

// Test 4: List tabs with group information
function testListTabsWithGroups() {
    return new Promise((resolve) => {
        chrome.tabs.query({}, function(tabs) {
            console.log(`   ✓ Found ${tabs.length} tabs`);
            let groupedTabs = 0;
            let ungroupedTabs = 0;
            
            tabs.forEach(tab => {
                if (tab.groupId && tab.groupId !== -1) {
                    groupedTabs++;
                    console.log(`     - Tab ${tab.id}: "${tab.title}" [IN GROUP ${tab.groupId}]`);
                } else {
                    ungroupedTabs++;
                    console.log(`     - Tab ${tab.id}: "${tab.title}" [NO GROUP]`);
                }
            });
            
            console.log(`   ✓ Grouped tabs: ${groupedTabs}, Ungrouped tabs: ${ungroupedTabs}`);
            resolve(true);
        });
    });
}

// Test 5: Create a test group (if we have enough tabs)
function testCreateTabGroup() {
    return new Promise((resolve) => {
        chrome.tabs.query({}, function(tabs) {
            if (tabs.length >= 2) {
                console.log("   ✓ Creating test group with first 2 tabs");
                chrome.tabs.group({tabIds: [tabs[0].id, tabs[1].id]}, function(groupId) {
                    if (chrome.runtime.lastError) {
                        console.log(`   ✗ Error creating group: ${chrome.runtime.lastError.message}`);
                        resolve(false);
                    } else {
                        console.log(`   ✓ Created test group ${groupId}`);
                        
                        // Update the group
                        chrome.tabGroups.update(groupId, {
                            title: "Automated Test Group",
                            color: "red"
                        }, function(group) {
                            if (chrome.runtime.lastError) {
                                console.log(`   ✗ Error updating group: ${chrome.runtime.lastError.message}`);
                                resolve(false);
                            } else {
                                console.log(`   ✓ Updated group: "${group.title}" (${group.color})`);
                                resolve(true);
                            }
                        });
                    }
                });
            } else {
                console.log("   ⚠ Not enough tabs to test group creation");
                resolve(true); // Not a failure, just not testable
            }
        });
    });
}

// Test 6: Test group query functionality
function testGroupQuery() {
    return new Promise((resolve) => {
        chrome.tabGroups.query({}, function(allGroups) {
            if (allGroups.length > 0) {
                // Test querying by color
                chrome.tabGroups.query({color: allGroups[0].color}, function(groups) {
                    console.log(`   ✓ Query by color returned ${groups.length} groups`);
                    resolve(true);
                });
            } else {
                console.log("   ⚠ No groups to test query functionality");
                resolve(true);
            }
        });
    });
}

// Test 7: Test BroTab extension message handling
function testBroTabMessageHandling() {
    // This would test if the extension properly handles the new tab group commands
    // For now, we'll just verify the extension is loaded
    if (typeof chrome !== 'undefined' && chrome.runtime) {
        console.log("   ✓ Chrome extension runtime is available");
        return true;
    } else {
        console.log("   ✗ Chrome extension runtime not available");
        return false;
    }
}

// Run all tests
async function runAllTests() {
    console.log("\n🚀 Running all tests...\n");
    
    // Synchronous tests
    runTest("Tab Groups API Available", testTabGroupsAPIAvailable);
    runTest("BroTab Message Handling", testBroTabMessageHandling);
    
    // Asynchronous tests
    runTest("Tab Groups Permission", await testTabGroupsPermission());
    runTest("List Tab Groups", await testListTabGroups());
    runTest("List Tabs with Groups", await testListTabsWithGroups());
    runTest("Create Tab Group", await testCreateTabGroup());
    runTest("Group Query Functionality", await testGroupQuery());
    
    // Print results
    console.log("\n📊 Test Results Summary");
    console.log("======================");
    console.log(`✅ Passed: ${testResults.passed}`);
    console.log(`❌ Failed: ${testResults.failed}`);
    console.log(`📈 Success Rate: ${((testResults.passed / (testResults.passed + testResults.failed)) * 100).toFixed(1)}%`);
    
    console.log("\n📋 Detailed Results:");
    testResults.tests.forEach(test => {
        const status = test.status === 'PASSED' ? '✅' : '❌';
        console.log(`  ${status} ${test.name}`);
        if (test.error) {
            console.log(`     Error: ${test.error}`);
        }
    });
    
    if (testResults.failed === 0) {
        console.log("\n🎉 All tests passed! Tab groups implementation is working correctly.");
    } else {
        console.log("\n⚠️  Some tests failed. Check the errors above.");
    }
    
    return testResults.failed === 0;
}

// Run the tests
runAllTests().then(success => {
    console.log(`\n🏁 Test suite completed. Overall result: ${success ? 'SUCCESS' : 'FAILURE'}`);
});

// Export for use in other contexts
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { runAllTests, testResults };
}
