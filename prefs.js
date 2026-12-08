// Hell/Dunkel und DE/EN. Läuft im <head>, damit beim Laden nichts umspringt.
// Ohne eigene Wahl gilt das System (prefers-color-scheme, navigator.language).
// ?theme=light|dark und ?lang=de|en überschreiben nur diesen Aufruf (zum Testen).
(() => {
  const root = document.documentElement, q = new URLSearchParams(location.search);
  const mq = matchMedia('(prefers-color-scheme: light)');
  const get = k => { try { return localStorage.getItem(k); } catch { return null; } };
  const set = (k, v) => { try { localStorage.setItem(k, v); } catch {} };
  const pick = (v, ok) => ok.includes(v) ? v : null;
  const THEMES = ['light', 'dark'], LANGS = ['de', 'en'];
  let theme = pick(q.get('theme'), THEMES) || pick(get('kingali-theme'), THEMES) || (mq.matches ? 'light' : 'dark');
  let lang = pick(q.get('lang'), LANGS) || pick(get('kingali-lang'), LANGS) ||
    (/^de/i.test(navigator.language || '') ? 'de' : 'en');

  const DICT = {
    de: {
      theme_light:'Helles Design einschalten', theme_dark:'Dunkles Design einschalten', lang_group:'Sprache',
      back15:'15 Sekunden zurück', fwd30:'30 Sekunden vor', prev:'Vorheriger Track', next:'Nächster Track',
      close:'Schliessen', share_dialog:'Set teilen', legal_nav:'Rechtliches', imprint:'IMPRESSUM', privacy:'DATENSCHUTZ',
      copy:'KOPIEREN', copied:'KOPIERT', select:'MARKIEREN', save:'SPEICHERN',
      archive:'ARCHIV', archive_name:'Archiv', tl_soon:'Tracklist folgt.', tl_none:'Für diese Nacht gibt es keine Tracklist.',
      play_label:(n, side) => `${n} Side ${side} abspielen`, share_set:'Link zu diesem Set teilen', share_tape:'Link zu diesem Tape teilen',
      share_text:date => `DJ KINGALI live im Fuchsbau, ${date}`
    },
    en: {
      theme_light:'Switch to light mode', theme_dark:'Switch to dark mode', lang_group:'Language',
      back15:'Back 15 seconds', fwd30:'Forward 30 seconds', prev:'Previous track', next:'Next track',
      close:'Close', share_dialog:'Share set', legal_nav:'Legal', imprint:'LEGAL NOTICE', privacy:'PRIVACY',
      copy:'COPY', copied:'COPIED', select:'SELECT', save:'SAVE',
      archive:'ARCHIVE', archive_name:'Archive', tl_soon:'Tracklist coming soon.', tl_none:'There is no tracklist for this night.',
      play_label:(n, side) => `Play ${n} Side ${side}`, share_set:'Share a link to this set', share_tape:'Share a link to this tape',
      share_text:date => `DJ KINGALI live at Fuchsbau, ${date}`
    }
  };

  const SUN = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.5v2.4M12 19.1v2.4M2.5 12h2.4M19.1 12h2.4M5.3 5.3 7 7M17 17l1.7 1.7M5.3 18.7 7 17M17 7l1.7-1.7"/></svg>';
  const MOON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" aria-hidden="true"><path d="M20 14.2A8.2 8.2 0 0 1 9.8 4 8.2 8.2 0 1 0 20 14.2z"/></svg>';
  let box = null;

  const t = key => DICT[lang][key];
  function paintTheme() {
    root.dataset.theme = theme;
    const m = document.querySelector('meta[name="theme-color"]');
    if (m) m.content = theme === 'light' ? '#f5f5fb' : '#06060f';
    if (!box) return;
    const b = box.querySelector('.pref-theme');
    b.innerHTML = theme === 'light' ? MOON : SUN;
    b.setAttribute('aria-label', t(theme === 'light' ? 'theme_dark' : 'theme_light'));
    b.title = b.getAttribute('aria-label');
  }
  function paintLang() {
    root.lang = lang;
    document.querySelectorAll('[data-i18n]').forEach(el => el.textContent = t(el.dataset.i18n));
    document.querySelectorAll('[data-i18n-aria]').forEach(el => el.setAttribute('aria-label', t(el.dataset.i18nAria)));
    if (box) {
      box.querySelector('.pref-lang').setAttribute('aria-label', t('lang_group'));
      box.querySelectorAll('[data-lang]').forEach(b => b.setAttribute('aria-pressed', b.dataset.lang === lang));
    }
    paintTheme();
    document.dispatchEvent(new Event('langchange'));
  }

  window.PREFS = { t, get lang() { return lang; } };
  paintTheme();
  root.lang = lang;
  mq.addEventListener('change', () => { if (!get('kingali-theme')) { theme = mq.matches ? 'light' : 'dark'; paintTheme(); } });

  document.addEventListener('DOMContentLoaded', () => {
    box = document.createElement('div');
    box.className = 'prefs';
    box.innerHTML = '<div class="pref-lang" role="group"><button type="button" data-lang="de" lang="de" aria-label="Deutsch">DE</button><button type="button" data-lang="en" lang="en" aria-label="English">EN</button></div><button type="button" class="pref-theme"></button>';
    box.addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b) return;
      if (b.dataset.lang) { lang = b.dataset.lang; set('kingali-lang', lang); paintLang(); }
      else { theme = theme === 'light' ? 'dark' : 'light'; set('kingali-theme', theme); paintTheme(); }
    });
    document.body.prepend(box);
    paintLang();
  });
})();
