# Testing Tab Groups Implementation

## Prerequisites

1. **Chrome Browser** (version 89 or later) - Tab groups are not available in older versions
2. **BroTab Extension** - The updated extension with tab groups support
3. **BroTab CLI** - The command-line interface

## Method 1: Manual Testing in Chrome

### Step 1: Install/Update the Extension

1. Open Chrome and go to `chrome://extensions/`
2. Enable "Developer mode" (toggle in top right)
3. Click "Load unpacked" and select the `brotab/extension/chrome/` directory
4. Verify the extension loads without errors

### Step 2: Create Test Tab Groups

1. Open several tabs in Chrome
2. Right-click on tabs and select "Add to new group" to create tab groups
3. Give groups different names and colors
4. Create some tabs that are NOT in groups

### Step 3: Test Tab Listing with Groups

1. Open Chrome DevTools (F12)
2. Go to Console tab
3. Run the following test script:

```javascript
// Test the tab groups functionality
console.log("=== Testing Tab Groups Implementation ===");

// Test 1: Check if tabGroups API is available
if (typeof chrome !== 'undefined' && chrome.tabGroups) {
    console.log("✓ chrome.tabGroups API is available");
} else {
    console.log("✗ chrome.tabGroups API is not available");
}

// Test 2: List all tab groups
chrome.tabGroups.query({}, function(groups) {
    console.log("Current tab groups:", groups.length);
    groups.forEach(group => {
        console.log(`  Group ${group.id}: "${group.title || 'Untitled'}" (${group.color}) - ${group.collapsed ? 'collapsed' : 'expanded'}`);
    });
});

// Test 3: List tabs with group information
chrome.tabs.query({}, function(tabs) {
    console.log("Current tabs with group info:");
    tabs.forEach(tab => {
        let groupInfo = "";
        if (tab.groupId && tab.groupId !== -1) {
            groupInfo = ` [IN GROUP ${tab.groupId}]`;
        } else {
            groupInfo = " [NO GROUP]";
        }
        console.log(`  Tab ${tab.id}: "${tab.title}"${groupInfo}`);
    });
});

// Test 4: Test creating a group (if we have at least 2 tabs)
chrome.tabs.query({}, function(tabs) {
    if (tabs.length >= 2) {
        console.log("Testing group creation...");
        chrome.tabs.group({tabIds: [tabs[0].id, tabs[1].id]}, function(groupId) {
            console.log(`✓ Created test group ${groupId}`);
            
            // Update the group
            chrome.tabGroups.update(groupId, {
                title: "Test Group",
                color: "red"
            }, function(group) {
                console.log(`✓ Updated group: ${JSON.stringify(group)}`);
            });
        });
    }
});
```

## Method 2: Test with BroTab CLI

### Step 1: Start the BroTab Mediator

```bash
# In the project directory
cd /home/bjohas/development/brotab/brotab-git
python -m brotab.mediator.runner
```

### Step 2: Test Tab Listing

In another terminal:

```bash
# List all tabs (should now include group information)
bt list

# Expected output format:
# 1.123    Tab Title    https://example.com    [GROUP:Work:blue]
# 1.124    Another Tab    https://google.com    [NO GROUP]
```

### Step 3: Test Group-Specific Commands

```bash
# These would be new commands that could be added to the CLI
# For now, you can test them by sending messages directly to the extension

# Test listing tab groups
# (This would require adding CLI commands to the Python backend)
```

## Method 3: Automated Testing Script

Create and run the automated test script:

```bash
# Run the automated test
node test_tab_groups_automated.js
```

## Method 4: Integration Testing

### Test with Real Browser Scenarios

1. **Multiple Windows**: Create tab groups in different Chrome windows
2. **Mixed Groups**: Have some tabs grouped and others ungrouped
3. **Group Operations**: Create, rename, recolor, and delete groups
4. **Tab Movement**: Move tabs between groups

### Expected Behaviors

1. **Tab Listing**: Should show group information for grouped tabs
2. **Group Listing**: Should list all groups with their properties
3. **Group Creation**: Should successfully create groups from tab IDs
4. **Group Updates**: Should update group titles, colors, and states
5. **Error Handling**: Should gracefully handle invalid group IDs or operations

## Troubleshooting

### Common Issues

1. **"chrome.tabGroups is undefined"**
   - Ensure Chrome version is 89 or later
   - Check that the extension has the "tabGroups" permission

2. **Group information not showing**
   - Verify tabs are actually in groups (not just visually grouped)
   - Check browser console for JavaScript errors

3. **Extension not loading**
   - Check manifest.json syntax
   - Verify all required permissions are present

### Debug Steps

1. Check Chrome extension console for errors
2. Verify manifest.json has "tabGroups" permission
3. Test with a minimal set of tabs first
4. Check that the extension is properly connected to the mediator

## Success Criteria

✅ Extension loads without errors  
✅ Tab listing shows group information  
✅ Group operations work correctly  
✅ No JavaScript errors in console  
✅ Backward compatibility maintained  
✅ Firefox gracefully handles missing functionality  

## Next Steps

After successful testing:

1. Add CLI commands to expose group functionality
2. Add group-based filtering to existing commands
3. Consider adding group management shortcuts
4. Document the new features for users
