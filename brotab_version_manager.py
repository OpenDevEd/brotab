#!/usr/bin/env python3
"""
BroTab Version Manager

This script manages version numbers for both the bt tool and browser extensions.
It keeps versions synchronized across all components and creates git tags.

Usage:
    python brotab_version_manager.py patch      # Increment patch (1.5.5 -> 1.5.6)
    python brotab_version_manager.py minor      # Increment minor (1.5.5 -> 1.6.0)
    python brotab_version_manager.py major      # Increment major (1.5.5 -> 2.0.0)
    python brotab_version_manager.py rc         # Increment release candidate (1.5.5 -> 1.5.5rc1, 1.5.5rc1 -> 1.5.5rc2)
    python brotab_version_manager.py set 1.5.7  # Set specific version
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


class VersionManager:
    def __init__(self):
        self.root_dir = Path(__file__).parent
        self.version_files = {
            'bt_tool': self.root_dir / 'brotab' / '__version__.py',
            'chrome_manifest': self.root_dir / 'brotab' / 'extension' / 'chrome' / 'manifest.json',
            'firefox_manifest': self.root_dir / 'brotab' / 'extension' / 'firefox' / 'manifest.json',
        }
    
    def get_current_version(self):
        """Get current version from bt tool version file."""
        version_file = self.version_files['bt_tool']
        if not version_file.exists():
            raise FileNotFoundError(f"Version file not found: {version_file}")
        
        content = version_file.read_text()
        match = re.search(r"__version__ = ['\"]([^'\"]+)['\"]", content)
        if not match:
            raise ValueError(f"Could not parse version from {version_file}")
        
        return match.group(1)
    
    def parse_version(self, version_str):
        """Parse version string into components."""
        # Handle release candidate versions like 1.5.5rc1
        rc_match = re.match(r'^(\d+)\.(\d+)\.(\d+)rc(\d+)$', version_str)
        if rc_match:
            major, minor, patch, rc = map(int, rc_match.groups())
            return {'major': major, 'minor': minor, 'patch': patch, 'rc': rc}
        
        # Handle revision versions like 1.5.5r1 (legacy support)
        revision_match = re.match(r'^(\d+)\.(\d+)\.(\d+)r(\d+)$', version_str)
        if revision_match:
            major, minor, patch, revision = map(int, revision_match.groups())
            return {'major': major, 'minor': minor, 'patch': patch, 'rc': revision}
        
        # Handle standard versions like 1.5.5
        version_match = re.match(r'^(\d+)\.(\d+)\.(\d+)$', version_str)
        if version_match:
            major, minor, patch = map(int, version_match.groups())
            return {'major': major, 'minor': minor, 'patch': patch, 'rc': None}
        
        raise ValueError(f"Invalid version format: {version_str}")
    
    def format_version(self, version_dict):
        """Format version dictionary back to string."""
        if version_dict['rc'] is not None:
            return f"{version_dict['major']}.{version_dict['minor']}.{version_dict['patch']}rc{version_dict['rc']}"
        else:
            return f"{version_dict['major']}.{version_dict['minor']}.{version_dict['patch']}"
    
    def increment_version(self, current_version, increment_type):
        """Increment version based on type."""
        version_dict = self.parse_version(current_version)
        
        if increment_type == 'rc':
            # Handle release candidate increments
            if version_dict['rc'] is None:
                # First RC for this version
                version_dict['rc'] = 1
            else:
                # Increment existing RC
                version_dict['rc'] += 1
        
        elif increment_type == 'patch':
            version_dict['patch'] += 1
            version_dict['rc'] = None
        
        elif increment_type == 'minor':
            version_dict['minor'] += 1
            version_dict['patch'] = 0
            version_dict['rc'] = None
        
        elif increment_type == 'major':
            version_dict['major'] += 1
            version_dict['minor'] = 0
            version_dict['patch'] = 0
            version_dict['rc'] = None
        
        else:
            raise ValueError(f"Unknown increment type: {increment_type}")
        
        return self.format_version(version_dict)
    
    def update_bt_version(self, new_version):
        """Update bt tool version file."""
        version_file = self.version_files['bt_tool']
        content = version_file.read_text()
        new_content = re.sub(
            r"__version__ = ['\"][^'\"]+['\"]",
            f"__version__ = '{new_version}'",
            content
        )
        version_file.write_text(new_content)
        print(f"Updated {version_file.relative_to(self.root_dir)}: {new_version}")
    
    def update_chrome_manifest(self, new_version):
        """Update Chrome extension manifest."""
        manifest_file = self.version_files['chrome_manifest']
        with open(manifest_file, 'r') as f:
            manifest = json.load(f)
        
        # Chrome extensions don't support rc versions, so strip rc
        clean_version = re.sub(r'rc\d+$', '', new_version)
        manifest['version'] = clean_version
        
        with open(manifest_file, 'w') as f:
            json.dump(manifest, f, indent=2)
        
        print(f"Updated {manifest_file.relative_to(self.root_dir)}: {clean_version}")
    
    def update_firefox_manifest(self, new_version):
        """Update Firefox extension manifest."""
        manifest_file = self.version_files['firefox_manifest']
        with open(manifest_file, 'r') as f:
            manifest = json.load(f)
        
        # Firefox extensions don't support rc versions, so strip rc
        clean_version = re.sub(r'rc\d+$', '', new_version)
        manifest['version'] = clean_version
        
        with open(manifest_file, 'w') as f:
            json.dump(manifest, f, indent=2)
        
        print(f"Updated {manifest_file.relative_to(self.root_dir)}: {clean_version}")
    
    def update_all_versions(self, new_version):
        """Update version in all files."""
        self.update_bt_version(new_version)
        self.update_chrome_manifest(new_version)
        self.update_firefox_manifest(new_version)
    
    def create_git_tag(self, version, message=None):
        """Create git tag for the version."""
        tag_name = f"v{version}"
        if message is None:
            message = f"Release {tag_name}"
        
        try:
            # Check if tag already exists
            result = subprocess.run(['git', 'tag', '-l', tag_name], 
                                  capture_output=True, text=True)
            if result.stdout.strip():
                print(f"Warning: Tag {tag_name} already exists")
                return False
            
            # Create the tag
            subprocess.run(['git', 'tag', '-a', tag_name, '-m', message], check=True)
            print(f"Created git tag: {tag_name}")
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"Error creating git tag: {e}")
            return False
    
    def commit_version_changes(self, new_version, old_version):
        """Commit version changes to git."""
        try:
            # Add all version files
            files_to_add = [str(f) for f in self.version_files.values()]
            subprocess.run(['git', 'add'] + files_to_add, check=True)
            
            # Commit changes
            commit_message = f"Bump version from {old_version} to {new_version}"
            subprocess.run(['git', 'commit', '-m', commit_message], check=True)
            print(f"Committed version changes: {commit_message}")
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"Error committing changes: {e}")
            return False


def main():
    parser = argparse.ArgumentParser(description='Manage BroTab versions')
    parser.add_argument('action', choices=['patch', 'minor', 'major', 'rc', 'set'],
                       help='Version increment action or "set" to specify version')
    parser.add_argument('version', nargs='?', 
                       help='Specific version when using "set" action')
    parser.add_argument('--no-tag', action='store_true',
                       help='Skip creating git tag')
    parser.add_argument('--no-commit', action='store_true',
                       help='Skip committing changes')
    
    args = parser.parse_args()
    
    if args.action == 'set' and not args.version:
        print("Error: Must specify version when using 'set' action")
        sys.exit(1)
    
    vm = VersionManager()
    
    try:
        current_version = vm.get_current_version()
        print(f"Current version: {current_version}")
        
        if args.action == 'set':
            new_version = args.version
            # Validate the version format
            vm.parse_version(new_version)
        else:
            new_version = vm.increment_version(current_version, args.action)
        
        print(f"New version: {new_version}")
        
        # Update all version files
        vm.update_all_versions(new_version)
        
        # Commit changes if requested
        if not args.no_commit:
            vm.commit_version_changes(new_version, current_version)
        
        # Create git tag for patch/minor/major releases (not rc)
        if not args.no_tag and args.action not in ['rc']:
            vm.create_git_tag(new_version)
        
        print(f"\nVersion updated successfully: {current_version} -> {new_version}")
        
        if args.action == 'rc':
            print("Note: Release candidate versions don't create git tags automatically.")
            print(f"Use 'python brotab_version_manager.py patch/minor/major' to create the next release.")
        
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
