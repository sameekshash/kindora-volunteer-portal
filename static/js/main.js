/**
 * KINDORA - Old Age Home Volunteer Coordination Portal
 * Main Front-End JavaScript Interactions
 */

document.addEventListener('DOMContentLoaded', function () {
  // Initialize Bootstrap tooltips
  var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
  tooltipTriggerList.map(function (tooltipTriggerEl) {
    return new bootstrap.Tooltip(tooltipTriggerEl);
  });

  // Auto-dismiss alert alerts after 5 seconds
  setTimeout(function () {
    var alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(function (alert) {
      var bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
      bsAlert.close();
    });
  }, 5000);

  // Set min date for visit booking date picker to tomorrow
  var dateInputs = document.querySelectorAll('input[type="date"].min-today');
  if (dateInputs.length > 0) {
    var today = new Date();
    today.setDate(today.getDate() + 1);
    var minDateStr = today.toISOString().split('T')[0];
    dateInputs.forEach(function (input) {
      input.setAttribute('min', minDateStr);
    });
  }

  // Demo Credentials Quick-Fill helper for login page
  window.fillDemoCredentials = function (role) {
    var emailInput = document.getElementById('login-email');
    var passwordInput = document.getElementById('login-password');
    if (!emailInput || !passwordInput) return;

    if (role === 'volunteer') {
      emailInput.value = 'volunteer@kindora.org';
      passwordInput.value = 'volunteer123';
    } else if (role === 'home_admin') {
      emailInput.value = 'sunshine@kindora.org';
      passwordInput.value = 'admin123';
    } else if (role === 'super_admin') {
      emailInput.value = 'admin@kindora.org';
      passwordInput.value = 'admin123';
    }
  };

  // Activity filter on Browse Activities page
  var activitySearchInput = document.getElementById('activitySearchInput');
  var activityCategoryFilter = document.getElementById('activityCategoryFilter');
  var activityHomeFilter = document.getElementById('activityHomeFilter');
  var activityCards = document.querySelectorAll('.activity-card-item');

  function filterActivities() {
    var searchVal = activitySearchInput ? activitySearchInput.value.toLowerCase().trim() : '';
    var catVal = activityCategoryFilter ? activityCategoryFilter.value.toLowerCase() : '';
    var homeVal = activityHomeFilter ? activityHomeFilter.value.toLowerCase() : '';

    activityCards.forEach(function (card) {
      var title = card.getAttribute('data-title') ? card.getAttribute('data-title').toLowerCase() : '';
      var cat = card.getAttribute('data-category') ? card.getAttribute('data-category').toLowerCase() : '';
      var home = card.getAttribute('data-home') ? card.getAttribute('data-home').toLowerCase() : '';
      var desc = card.getAttribute('data-description') ? card.getAttribute('data-description').toLowerCase() : '';

      var matchesSearch = !searchVal || title.includes(searchVal) || desc.includes(searchVal);
      var matchesCat = !catVal || cat === catVal;
      var matchesHome = !homeVal || home === homeVal;

      if (matchesSearch && matchesCat && matchesHome) {
        card.style.display = '';
      } else {
        card.style.display = 'none';
      }
    });

    // Show empty state if nothing found
    var visibleCount = 0;
    activityCards.forEach(function (c) {
      if (c.style.display !== 'none') visibleCount++;
    });

    var emptyState = document.getElementById('noActivitiesNotice');
    if (emptyState) {
      emptyState.style.display = visibleCount === 0 ? 'block' : 'none';
    }
  }

  if (activitySearchInput) activitySearchInput.addEventListener('input', filterActivities);
  if (activityCategoryFilter) activityCategoryFilter.addEventListener('change', filterActivities);
  if (activityHomeFilter) activityHomeFilter.addEventListener('change', filterActivities);
});
