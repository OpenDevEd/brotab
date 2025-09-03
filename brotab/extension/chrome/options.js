// Saves options to chrome.storage
function save_options() {
  var instanceIdentifier = document.getElementById('instanceIdentifier').value;
  var status = document.getElementById('status');
  
  // Check if chrome.storage is available
  if (!chrome.storage || !chrome.storage.sync) {
    status.textContent = 'Error: Storage API not available';
    status.className = 'status error';
    status.style.display = 'block';
    setTimeout(function() {
      status.style.display = 'none';
    }, 3000);
    return;
  }
  
  chrome.storage.sync.set({
    instanceIdentifier: instanceIdentifier
  }, function() {
    // Check for errors
    if (chrome.runtime.lastError) {
      status.textContent = 'Error saving settings: ' + chrome.runtime.lastError.message;
      status.className = 'status error';
      status.style.display = 'block';
      setTimeout(function() {
        status.style.display = 'none';
      }, 3000);
    } else {
      // Update status to let user know options were saved.
      status.textContent = 'Settings saved successfully!';
      status.className = 'status success';
      status.style.display = 'block';
      setTimeout(function() {
        status.style.display = 'none';
      }, 3000);
    }
  });
}

// Restores select box using the preferences
// stored in chrome.storage.
function restore_options() {
  // Check if chrome.storage is available
  if (!chrome.storage || !chrome.storage.sync) {
    console.error('Storage API not available');
    return;
  }
  
  chrome.storage.sync.get({
    instanceIdentifier: '[none]'
  }, function(items) {
    if (chrome.runtime.lastError) {
      console.error('Error loading settings:', chrome.runtime.lastError.message);
      return;
    }
    document.getElementById('instanceIdentifier').value = items.instanceIdentifier;
  });
}
document.addEventListener('DOMContentLoaded', restore_options);
document.getElementById('save').addEventListener('click',
    save_options);
