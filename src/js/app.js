/* Mandy's House Ideas — age gate, client-side library search and random pick. */
(function () {
  'use strict';

  var AGE_KEY = 'mh-ideas-age-ok';
  var root = document.body.dataset.root || '';
  var gate = document.getElementById('age-gate');

  function isApproved() {
    try {
      return window.localStorage.getItem(AGE_KEY) === 'yes';
    } catch (err) {
      return false;
    }
  }

  function lockContent(locked) {
    var content = document.getElementById('content');
    if (content) {
      content.inert = locked;
    }
  }

  if (gate) {
    if (isApproved()) {
      gate.remove();
      document.body.classList.remove('age-locked');
      lockContent(false);
    } else {
      document.body.classList.add('age-locked');
      lockContent(true);
      var focusable = gate.querySelectorAll('button, a[href]');
      if (focusable.length) {
        focusable[0].focus();
      }
      gate.addEventListener('keydown', function (event) {
        if (event.key === 'Tab' && focusable.length) {
          var first = focusable[0];
          var last = focusable[focusable.length - 1];
          if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last.focus();
          } else if (!event.shiftKey && document.activeElement === last) {
            event.preventDefault();
            first.focus();
          }
        }
      });
    }
  }

  function approve(button) {
    try {
      window.localStorage.setItem(AGE_KEY, 'yes');
    } catch (err) {
      /* Local storage may be unavailable in private modes. */
    }
    if (gate) {
      gate.remove();
      document.body.classList.remove('age-locked');
      lockContent(false);
    }
    if (button && button.dataset.redirect) {
      window.location.href = button.dataset.redirect;
    }
  }

  Array.prototype.forEach.call(document.querySelectorAll('[data-age-approve]'), function (button) {
    button.addEventListener('click', function () {
      approve(button);
    });
  });

  /* Search ----------------------------------------------------------------- */
  var searchRoot = document.querySelector('[data-search-results]');
  if (searchRoot && window.MH_IDEAS) {
    var form = document.querySelector('[data-search-form]');
    var input = document.getElementById('search-q');
    var count = document.querySelector('[data-search-count]');
    var empty = document.querySelector('[data-search-empty]');
    var items = window.MH_IDEAS.media || [];

    function esc(value) {
      return String(value == null ? '' : value)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
    }

    function card(item) {
      var kind = item.type === 'video' ? 'Video' : 'Photo';
      var thumb = root + (item.poster || item.src);
      var extra = item.duration ? ' \u00b7 ' + esc(item.duration) : '';
      var tags = (item.tags || [])
        .slice(0, 3)
        .map(function (tag) {
          return '<span class="tag">' + esc(tag) + '</span>';
        })
        .join('');
      return (
        '<article class="card">' +
        '<a class="card__media" href="' +
        root +
        item.url +
        '" aria-label="Open ' +
        esc(item.title) +
        '">' +
        '<img src="' +
        thumb +
        '" width="' +
        item.width +
        '" height="' +
        item.height +
        '" loading="lazy" alt="' +
        esc(item.alt) +
        '">' +
        '<span class="badge">' +
        kind +
        extra +
        '</span></a>' +
        '<div class="card__body"><p class="eyebrow">' +
        kind +
        ' \u00b7 ' +
        esc(item.categoryName) +
        '</p><h3 class="card__title"><a href="' +
        root +
        item.url +
        '">' +
        esc(item.title) +
        '</a></h3><p class="card__caption">' +
        esc(item.caption) +
        '</p><p class="card__tags">' +
        tags +
        '</p></div></article>'
      );
    }

    function render() {
      var query = (input.value || '').trim().toLowerCase();
      var matches = items.filter(function (item) {
        if (!query) return true;
        return (
          item.search.indexOf(query) !== -1 ||
          item.title.toLowerCase().indexOf(query) !== -1 ||
          item.categoryName.toLowerCase().indexOf(query) !== -1
        );
      });
      searchRoot.innerHTML = matches.map(card).join('');
      if (count) {
        count.textContent = matches.length + (matches.length === 1 ? ' item' : ' items');
      }
      if (empty) {
        empty.hidden = matches.length !== 0;
      }
      searchRoot.hidden = matches.length === 0;
    }

    var params = new URLSearchParams(window.location.search);
    if (params.get('q')) {
      input.value = params.get('q');
    }
    if (form) {
      form.addEventListener('submit', function (event) {
        event.preventDefault();
        var q = (input.value || '').trim();
        var url = q ? '?q=' + encodeURIComponent(q) : window.location.pathname;
        window.history.replaceState(null, '', url);
        render();
      });
    }
    input.addEventListener('input', function () {
      var q = (input.value || '').trim();
      var url = q ? '?q=' + encodeURIComponent(q) : window.location.pathname;
      window.history.replaceState(null, '', url);
      render();
    });
    render();
  }

  /* Random ------------------------------------------------------------------ */
  if (document.body.dataset.page === 'random' && window.MH_IDEAS) {
    var library = window.MH_IDEAS.media || [];
    if (library.length) {
      var pick = library[Math.floor(Math.random() * library.length)];
      window.setTimeout(function () {
        window.location.replace(root + pick.url);
      }, 450);
    }
  }
})();
