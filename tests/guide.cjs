// Run with social-edit node tests/guide.cjs. Set SOCIAL_BROWSER to a Chrome executable if needed.
// Set GUIDE_URL to test a deployment. For Playwright WebKit, add --webkit.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { pathToFileURL } = require('node:url');
const { chromium, webkit } = require('playwright');

const root = path.join(__dirname, '..');
const url = process.env.GUIDE_URL || pathToFileURL(path.join(root, 'docs/index.html')).href;
const apple = process.argv.includes('--webkit');
const text = fs.readFileSync(path.join(root, 'prompt-he.txt'), 'utf8').trim();
async function test(browser, mobile) {
  const ctx = await browser.newContext({
    viewport: mobile ? { width: 390, height: 844 } : { width: 1440, height: 900 },
    reducedMotion: 'reduce',
    colorScheme: 'light',
    ...(apple ? {} : { permissions: ['clipboard-read', 'clipboard-write'] }),
  });
  const p = await ctx.newPage();
  const errors = [];
  p.on('pageerror', (e) => errors.push(e.message));
  p.on('response', (r) => {
    if (r.status() >= 400) errors.push(r.url());
  });
  p.setDefaultTimeout(5000);
  await p.goto(url, { waitUntil: 'load', timeout: 20000 });
  await p.evaluate(() => document.fonts.ready);
  const click = (q) => p.locator(q).click();
  const copy = async (id) => {
    const button = p.locator(id);
    const expected = await button.evaluate((b) => document.getElementById(b.dataset.copy).textContent);
    await button.click();
    if (apple) {
      // Clipboard permissions vary under WebKit automation. Check either browser path.
      await p.waitForFunction(
        (q) =>
          document.querySelector('#manual[open]') || document.querySelector(q).classList.contains('copied'),
        id,
      );
      if (await p.locator('#manual').isVisible()) {
        assert.equal(await p.locator('textarea').inputValue(), expected);
        await p.keyboard.press('Escape');
      }
    } else {
      await p.waitForFunction(([id]) => document.querySelector(id).classList.contains('copied'), [id]);
      assert.equal(await p.evaluate(() => navigator.clipboard.readText()), expected);
    }
  };
  const chapter = async (id) => {
    if (mobile) await p.selectOption('#picker', id);
    else await click('.chapters a[href="#' + id + '"]');
    assert.equal(await p.locator('article:visible').getAttribute('id'), id);
    assert.equal(await p.locator('#picker').inputValue(), id);
    assert.equal(new URL(p.url()).hash, '#' + id);
  };
  assert.equal(await p.locator('#install-prompt').textContent(), text);
  assert.ok(text.includes('--learn auto'));
  assert.ok((await p.locator('#taste').textContent()).includes('השהה את הלמידה'));
  assert.ok(
    await p.evaluate(() => {
      const ids = Array.from(document.querySelectorAll('[id]'), (n) => n.id);
      return ids.length === new Set(ids).size;
    }),
  );
  await copy('#copy-install');
  await click('.toggle');
  await p.waitForFunction(() => Number(document.querySelector('input').value) > 0.16);
  await click('.toggle');
  assert.equal(await p.locator('.reel').getAttribute('data-shot'), '0');
  for (const [time, shot] of [
    [3, '1'],
    [5.5, '2'],
    [6.95, '2'],
  ]) {
    await p.locator('input').evaluate((n, t) => {
      n.value = t;
      n.dispatchEvent(new Event('input'));
    }, time);
    assert.equal(await p.locator('.reel').getAttribute('data-shot'), shot);
  }
  await click('.toggle');
  await p.waitForFunction(() => document.querySelector('.time input').value === '7');
  await click('.theme');
  assert.equal(await p.locator('html').getAttribute('data-theme'), 'dark');
  if (mobile) {
    await click('.nav-toggle');
    await p.keyboard.press('Escape');
    assert.equal(await p.locator('.nav-toggle').getAttribute('aria-expanded'), 'false');
    await click('.nav-toggle');
  }
  await click('nav a[href="#setup"]');
  await p.waitForSelector('.mast a[href="#setup"][aria-current="location"]', { timeout: 1800, state: 'attached' });
  await copy('.sheet .copy');
  await click('[href="#test"]');
  assert.ok(await p.locator('#test[open]').count());
  const topics = await p.locator('.pages article').evaluateAll((nodes) => nodes.map((n) => n.id));
  assert.equal(topics.length, 10);
  if (mobile) await click('.nav-toggle');
  await click('.mast a[href="#taste"]');
  await p.waitForSelector('article#taste:visible');
  assert.equal(await p.locator('#taste .copy').count(), 4);
  await click('.hero-actions .text-link');
  await p.waitForURL((u) => u.hash === '#examples');
  await chapter('brief');
  await p.goBack();
  await p.waitForSelector('article#cover:visible');
  assert.equal(new URL(p.url()).hash, '#examples');
  let prompts = 0;
  for (const slug of topics) {
    await chapter(slug);
    assert.ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    for (const button of await p.locator('article:visible .copy').all()) {
      await copy('[data-copy="' + (await button.getAttribute('data-copy')) + '"]');
      prompts++;
    }
    if (slug === 'edits') {
      for(const opt of ['above','below']) {
        await click('[data-position="'+opt+'"]');
        assert.equal(await p.locator('[data-position][aria-pressed="true"]').count(),1);
        assert.ok((await p.locator('#trial-answer').textContent()).includes(opt==='above'?'מעל':'מתחת'));
      }
    }
    if (slug === 'cover') {
      let responses = new Set();
      for (let id of [2, 1, 0]) {
        await click('[data-choice="' + id + '"]');
        await copy('[data-copy="prompt-0"]');
        responses.add(await p.locator('#prompt-0').textContent());
      }
      assert.equal(responses.size, 3);
    }
    if (slug === 'formats') {
      for (const button of await p.locator('.zoom').all()) {
        await button.click();
        await p.locator('dialog[open] img').evaluate((img) => img.decode());
        await p.keyboard.press('Escape');
      }
    }
  }
  assert.equal(prompts, 18);
  assert.equal(await p.locator('#next').isDisabled(), true);
  await click('#prev');
  assert.equal(await p.locator('article:visible').getAttribute('id'), 'insights');
  await p.goBack();
  await p.waitForSelector('article#next-job:visible');
  await chapter('shots');
  await p.reload({ timeout: 18000 });
  await p.waitForSelector('#shots:visible');
  assert.equal(await p.locator('html').getAttribute('data-theme'), 'dark');
  for (const prefix of ['/', '$']) {
    await click('[data-prefix="' + prefix + '"]');
    for (const entry of await p.locator('.code').all()) {
      const name = await entry.getAttribute('data-copy');
      assert.equal(await entry.innerText(), prefix + 'social-' + name.slice(6));
      await copy('[data-copy="' + name + '"]');
    }
  }
  await p.evaluate(() =>
    Object.defineProperty(navigator, 'clipboard', { value: undefined, configurable: true }),
  );
  await click('#copy-install');
  await p.waitForSelector('#manual[open]');
  const manual = await p
    .locator('#manual textarea')
    .evaluate((e) => [e.value, e.selectionStart, e.selectionEnd]);
  assert.deepEqual(manual, [text, 0, text.length]);
  await p.keyboard.press('Escape');
  assert.deepEqual(errors, []);
  if (mobile) {
    const linked = await ctx.newPage();
    await linked.goto(url + '#formats', { timeout: 18000 });
    await linked.evaluate(() => document.fonts.ready);
    await linked.waitForFunction(
      () => {
        const header = document.querySelector('.mast').getBoundingClientRect();
        const picker = document.querySelector('#picker').getBoundingClientRect();
        return picker.top >= header.bottom && picker.bottom < innerHeight;
      },
      null,
      { timeout: 3000 },
    );
    assert.equal(await linked.locator('article:visible').getAttribute('id'), 'formats');
  }
  await ctx.close();
  console.log(apple ? 'WebKit' : 'Chromium', mobile ? 'phone' : 'desktop', 'passed');
}
(async () => {
  const browser = apple
    ? await webkit.launch()
    : await chromium.launch({
        executablePath: process.env.SOCIAL_BROWSER || undefined,
        args: ['--disable-gpu'],
      });
  try {
    for (const mobile of [false, true]) await test(browser, mobile);
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
