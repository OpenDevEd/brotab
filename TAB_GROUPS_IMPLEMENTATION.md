# Tab Groups Implementation for BroTab Chrome Extension

## Overview
This implementation adds Chrome tab groups support to the BroTab extension, allowing users to view, create, and manage tab groups from the command line.

## Changes Made

### 1. Manifest Updates
- Added `"tabGroups"` permission to `brotab/extension/chrome/manifest.json`

### 2. Enhanced Tab Listing
- Modified `listTabsOnSuccess()` and `queryTabsOnSuccess()` functions to include group information
- New format: `windowId.tabId    title    url    [GROUP:title:color]`
- Group information is only shown for tabs that are actually in groups

### 3. New API Endpoints
Added the following new command handlers:

#### `list_tab_groups`
Lists all tab groups with format: `groupId    title    color    windowId    state`
- State is either "collapsed" or "expanded"

#### `query_tab_groups`
Query tab groups with specific criteria (similar to existing tab query functionality)

#### `create_tab_group`
Create a new tab group from specified tab IDs
- Optional: Set title and color during creation

#### `update_tab_group`
Update an existing tab group's properties (title, color, collapsed state)

#### `ungroup_tabs`
Remove tabs from their current groups

#### `move_tab_group`
Move a tab group to a different position

## Usage Examples

### List tabs with group information
```bash
bt list
# Output: 1.123    My Tab    https://example.com    [GROUP:Work:blue]
```

### List all tab groups
```bash
# This would be a new command that could be added to the CLI
# Command: list_tab_groups
# Output: 456    Work    blue    1    expanded
```

### Create a tab group
```bash
# This would be a new command that could be added to the CLI
# Command: create_tab_group with tab_ids and optional group_options
```

## Browser Compatibility

- **Chrome**: Full support with `chrome.tabGroups` API (Chrome 89+)
- **Firefox**: No native tab groups support - these features will not work

## Testing

A test script `test_tab_groups.js` has been created to verify the implementation works correctly.

## Future Enhancements

1. Add CLI commands to the Python backend to expose these new features
2. Add group-based filtering to existing commands
3. Add group management commands (create, update, delete groups)
4. Consider implementing custom tab grouping for Firefox (not native, but could be simulated)

## Notes

- The implementation gracefully handles browsers without tab groups support
- Group information is fetched asynchronously to ensure accuracy
- The existing tab listing format is preserved with group info as an additional field
