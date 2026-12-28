'use strict';

const one = (selector, node = document) => node.querySelector(selector);
const all = (selector, node = document) => [...node.querySelectorAll(selector)];
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const small = matchMedia('(max-width: 970px)');
const nav = one('#sections');
const toggle = one('.nav-toggle');
const themeButton = one('.theme');
const dark = matchMedia('(prefers-color-scheme: dark)');

function theme(value) {
  document.documentElement.dataset.theme = value;
  themeButton.setAttribute('aria-label', value === 'dark' ? 'מעבר למצב בהיר' : 'מעבר למצב כהה');
  one('meta[name="theme-color"]').content = value === 'dark' ? '#191715' : '#fbfaf7';
}
function defaultTheme() {
  let saved;
  try {
    saved = localStorage.getItem('creator-theme');
  } catch {}
  theme(['light', 'dark'].includes(saved) ? saved : dark.matches ? 'dark' : 'light');
}
defaultTheme();
dark.addEventListener('change', defaultTheme);
themeButton.addEventListener('click', () => {
  const value = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  theme(value);
  try {
    localStorage.setItem('creator-theme', value);
  } catch {}
});

function menu(open) {
  nav.classList.toggle('open', open);
  toggle.setAttribute('aria-expanded', String(open));
  toggle.setAttribute('aria-label', open ? 'סגירת תפריט' : 'פתיחת תפריט');
}
toggle.addEventListener('click', () => {
  menu(!nav.classList.contains('open'));
  if (nav.classList.contains('open')) one('a', nav).focus();
});
small.addEventListener('change', () => menu(false));
document.addEventListener('keydown', (event) => {
  if (event.key === 'Escape' && nav.classList.contains('open')) {
    menu(false);
    toggle.focus();
  }
});
document.addEventListener('click', (event) => {
  if (!toggle.contains(event.target)) menu(false);
});
document.addEventListener('focusin', (event) => {
  if (!event.target.closest('.mast')) menu(false);
});

const notice = one('.notice');
const manual = one('#manual');
let timer;
function announce(message) {
  notice.textContent = message;
  notice.classList.add('shown');
  clearTimeout(timer);
  timer = setTimeout(() => notice.classList.remove('shown'), 3500);
}
function resetCopy(button) {
  button.classList.remove('copied');
  clearTimeout(button.reset);
  const label = one('span', button);
  if (label?.dataset.label) label.textContent = label.dataset.label;
  button.style.minWidth = '';
}
for (const button of all('[data-copy]')) {
  button.addEventListener('click', async () => {
    const text = document.getElementById(button.dataset.copy).textContent.trim();
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      const field = one('textarea', manual);
      field.value = text;
      manual.showModal();
      field.focus();
      field.select();
      return;
    }
    resetCopy(button);
    const label = one('span', button);
    if (label) {
      button.style.minWidth = button.offsetWidth + 'px';
      label.dataset.label = label.textContent;
      label.textContent = 'הועתק';
    }
    button.classList.add('copied');
    announce(
      button.dataset.copy === 'install-prompt'
        ? 'הבקשה הועתקה. הדביקו אותה בשיחה עם הסוכן במחשב.'
        : button.classList.contains('code')
          ? 'שם המיומנות הועתק'
          : 'הבקשה הועתקה',
    );
    button.reset = setTimeout(() => resetCopy(button), 2800);
  });
}
for (const option of all('[data-prefix]')) {
  option.addEventListener('click', () => {
    for (const item of all('[data-prefix]')) item.setAttribute('aria-pressed', String(item === option));
    for (const code of all('code[id^="skill-"]')) {
      resetCopy(code.parentElement);
      code.textContent = option.dataset.prefix + code.textContent.slice(1);
    }
  });
}

// The poster is the middle shot. The preview itself starts on the empty cup.
const reel = one('.reel');
const play = one('.toggle', reel);
const scrub = one('.time input', reel);
const clock = one('.time span', reel);
let position = 0;
let start;
let animation;
function draw(time) {
  position = Math.min(7, Math.max(0, time));
  const frame = position < 2 ? 0 : position < 5 ? 1 : 2;
  const fraction = (position - [0, 2, 5][frame]) / [2, 3, 2][frame];
  reel.dataset.shot = frame;
  reel.style.setProperty('--zoom', 1 + fraction * 0.065);
  scrub.value = position;
  scrub.style.setProperty('--at', (position / 7) * 100 + '%');
  clock.textContent = '0:0' + Math.ceil(7 - position);
}
function pause() {
  cancelAnimationFrame(animation);
  reel.classList.remove('playing');
  play.setAttribute('aria-label', position === 7 ? 'ניגון חוזר' : 'ניגון הדוגמה');
}
function tick(now) {
  draw((now - start) / 1000);
  if (position >= 7) pause();
  else animation = requestAnimationFrame(tick);
}
play.addEventListener('click', () => {
  if (reel.classList.contains('playing')) return pause();
  if (position >= 7) draw(0);
  start = performance.now() - position * 1000;
  reel.classList.add('playing');
  play.setAttribute('aria-label', 'השהיית הדוגמה');
  animation = requestAnimationFrame(tick);
});
scrub.addEventListener('input', () => {
  draw(Number(scrub.value));
  start = performance.now() - position * 1000;
});
document.addEventListener('visibilitychange', () => {
  if (document.hidden) pause();
});
new IntersectionObserver((entries) => {
  if (!entries[0].isIntersecting) pause();
}).observe(reel);

// Each choice changes the feedback the manager can copy, without saving a preference.
const response = one('#prompt-0');
const choices = [
  response.textContent,
  'החלף את הקאבר בתמונה האמצעית. הפעם חשוב לנו להראות את הספל כחלק מטקס הקפה של הבוקר. השאר את המקינטה והפולים בפריים. שמור את ההנחיה לקמפיין הזה בלבד.',
  'השאר את תקריב הקפה בקאבר. בפוסט הזה אנחנו רוצים להדגיש את המרקם. בשקף הבא הראה את הספל כולו, כולל הידית. זו בחירה לפוסט הזה בלבד.',
];
for (const shot of all('[data-choice]')) {
  shot.addEventListener('click', () => {
    for (const item of all('[data-choice]')) item.setAttribute('aria-pressed', String(item === shot));
    response.textContent = choices[Number(shot.dataset.choice)];
    resetCopy(one('[data-copy="prompt-0"]'));
  });
}

const chapters = all('.chapters a');
const articles = all('.pages article');
const picker = one('#picker');
const prev = one('#prev');
const next = one('#next');
let selected = 0;
function selectChapter(n) {
  selected = n;
  articles.forEach((article, i) => {
    article.hidden = i !== n;
    if (i === n) chapters[i].setAttribute('aria-current', 'page');
    else chapters[i].removeAttribute('aria-current');
  });
  picker.value = articles[n].id;
  requestAnimationFrame(highlight);
  prev.disabled = n === 0;
  next.disabled = n === articles.length - 1;
  one('.paging span').textContent = n + 1 + ' מתוך ' + articles.length;
}
function show(n, save) {
  if (!articles[n]) return;
  selectChapter(n);
  const hash = '#' + articles[n].id;
  if (save && location.hash !== hash) history.pushState(null, '', hash);
  const reader = one('.reader');
  // Keep the chooser in view on small screens and when paging from below.
  const y = reader.getBoundingClientRect().top;
  if (y < one('.mast').offsetHeight || y > innerHeight * 0.42) {
    reader.scrollIntoView({ block: 'start', behavior: reduced.matches ? 'instant' : 'smooth' });
  }
  one('h3', articles[n]).focus({ preventScroll: true });
}
chapters.forEach((link, i) =>
  link.addEventListener('click', (event) => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    show(i, true);
  }),
);
prev.addEventListener('click', () => show(selected - 1, true));
next.addEventListener('click', () => show(selected + 1, true));
picker.addEventListener('change', () => show(picker.selectedIndex, true));
function route() {
  const n = articles.findIndex((article) => '#' + article.id === location.hash);
  if (n !== -1) show(n, false);
  else if (location.hash === '#examples' || !location.hash) selectChapter(0);
  if (location.hash === '#test') one('#test').open = true;
}
one('[href="#test"]').addEventListener('click', () => {
  one('#test').open = true;
});
window.addEventListener('hashchange', route);
selectChapter(0);
one('.examples').classList.add('ready');
route();

const gallery = one('dialog:not(#manual)');
for (const item of all('[data-preview]'))
  item.addEventListener('click', () => {
    const img = one('img', gallery);
    img.src = item.dataset.preview;
    img.alt = one('img', item).alt;
    gallery.showModal();
  });
for (const dialog of all('dialog'))
  dialog.addEventListener('click', (event) => {
    if (event.target === dialog) dialog.close();
  });

const links = all('a', nav);
const sections = links.map((link) => one(link.hash));
function highlight() {
  const current = sections.findLastIndex(
    (section) => section.getClientRects().length && section.getBoundingClientRect().top < innerHeight * 0.32,
  );
  const atEnd = scrollY + innerHeight >= document.documentElement.scrollHeight - 4;
  links.forEach((link, i) => {
    if (i === (atEnd ? links.length - 1 : current)) link.setAttribute('aria-current', 'location');
    else link.removeAttribute('aria-current');
  });
}
let scheduled = false;
window.addEventListener(
  'scroll',
  () => {
    if (!scheduled) {
      scheduled = true;
      requestAnimationFrame(() => {
        highlight();
        scheduled = false;
      });
    }
  },
  { passive: true },
);
window.addEventListener('resize', highlight);
window.addEventListener('load', highlight);
highlight();

let previouslyOpen;
window.addEventListener('beforeprint', () => {
  previouslyOpen = all('details:not([open])');
  previouslyOpen.forEach((item) => {
    item.open = true;
  });
});
window.addEventListener('afterprint', () =>
  previouslyOpen?.forEach((item) => {
    item.open = false;
  }),
);

for (const button of all('[data-position]')) {
  button.addEventListener('click', () => {
    for (const other of all('[data-position]')) other.setAttribute('aria-pressed', String(button === other));
    one('#trial-answer').textContent = button.dataset.position === 'above'
      ? '״בחרתי בכותרת מעל לתמונה כדי שיקראו אותה לפני שיראו את הספל. זה נכון רק לקאבר הזה.״'
      : '״בחרתי בכותרת מתחת לתמונה כי אני רוצה שהספל יתפוס את העין ראשון. נסה את זה גם בקאבר הבא של המותג.״';
  });
}
