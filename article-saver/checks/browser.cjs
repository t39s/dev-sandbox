const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const { chromium, webkit } = require('playwright');

const engine = process.env.BROWSER === 'webkit' ? webkit : chromium;
const site = 'https://article-saver.test';
const files = {
  '/index.html': path.resolve(__dirname, '../index.html'),
  '/checks/fixture.html': path.resolve(__dirname, 'fixture.html'),
};
const fixtureUrl = site + '/checks/fixture.html';

async function invoke(page, code, answers, signal) {
  const seen = [];
  const onDialog = async dialog => {
    seen.push(dialog.type());
    const answer = answers.shift();
    await (answer === null || answer === undefined ? dialog.dismiss() : dialog.accept(answer));
  };
  page.on('dialog', onDialog);
  try {
    const complete = signal();
    // Exercise the generated javascript: URL through a browser navigation.
    await page.evaluate(bookmark => { location.href = bookmark; }, code);
    const result = await complete;
    assert.equal(answers.length, 0, 'All expected dialogs reached');
    return { result, seen };
  } finally {
    page.off('dialog', onDialog);
  }
}

async function main() {
  const browser = await engine.launch({
    ...(process.env.BROWSER_PATH ? { executablePath: process.env.BROWSER_PATH } : {}),
  });
  try {
    const page = await browser.newPage({ acceptDownloads: true, viewport: { width: 375, height: 812 } });
    const unexpected = [];
    let exported;
    await page.route('**/*', async route => {
      const url = new URL(route.request().url());
      if (url.origin === site && files[url.pathname]) {
        await route.fulfill({ path: files[url.pathname], contentType: 'text/html; charset=utf-8' });
      } else if (url.href === site + '/export.html') {
        await route.fulfill({ body: exported, contentType: 'text/html; charset=utf-8' });
      } else {
        unexpected.push(url.href);
        await route.abort();
      }
    });
    await page.goto(site + '/index.html');
    const code = await page.locator('#code').inputValue();
    assert.ok(code.startsWith('javascript:'));
    assert.equal(await page.locator('#bookmark').getAttribute('href'), code);
    await page.locator('a[href="checks/fixture.html"]').click();
    assert.equal(page.url(), fixtureUrl);

    for (const format of ['html', 'md']) {
      await page.goto(fixtureUrl);
      if (format === 'md') await page.getByRole('button', { name: 'Custom disclosure' }).click();
      await page.evaluate(() => {
        const sample = document.createElement('p');
        sample.setAttribute('style', 'color: red');
        sample.setAttribute('onclick', '');
        sample.innerHTML = '<a id="invalid-url" href="data:text/plain,example">Data URL</a>' +
          '<img alt="Diagram" src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7">' +
          '<form><input value="Form field"></form><script type="application/json">{}</script>';
        document.querySelector('article').append(sample);
      });
      const { result: download, seen } = await invoke(page, code, ['article', '', format],
        () => page.waitForEvent('download', { timeout: 5000 }));
      assert.deepEqual(seen, ['prompt', 'confirm', 'prompt']);
      const data = await fs.readFile(await download.path(), 'utf8');
      assert.ok(download.suggestedFilename().endsWith('.' + format));
      assert.ok(data.includes('Пример'), format + ' download contains the original UTF-8 text');
      if (format === 'html') {
        assert.match(data, /http-equiv="Content-Security-Policy"/i);
      } else {
        assert.equal(data.trimEnd().split('\n').length, 3, 'Two complete Markdown HTML blocks');
        assert.ok(data.includes('line one&#10;&#10;line three'));
      }
      // The Markdown viewer supplies its own HTML document and character encoding.
      exported = format === 'md' ? '<!doctype html><meta charset="utf-8">' + data : data;
      await page.goto(site + '/export.html');
      const body = await page.locator('body').textContent();
      for (const phrase of ['Пример', 'First paragraph', 'Hidden native text', 'Nested text', 'Nested item',
        'Footnote', 'Last paragraph', 'Captured:', 'Source: ' + fixtureUrl, '[Изображение: Diagram]']) {
        assert.ok(body.includes(phrase), phrase);
      }
      for (const phrase of ['Explicit hidden', 'Aria hidden', 'Outside article', 'Hidden ancestor']) {
        assert.ok(!body.includes(phrase), phrase);
      }
      assert.equal(body.includes('Manually revealed text'), format === 'md');
      assert.ok(body.indexOf('First paragraph') < body.indexOf('Last paragraph'));
      assert.equal(await page.locator('details[open] details[open]').count(), 1);
      assert.equal(await page.locator('ol[reversed][start="4"][type="A"] ul li').textContent(), 'Nested item');
      assert.equal(await page.locator('table td[colspan="2"]').textContent(), 'Value');
      assert.equal(await page.locator('pre').textContent(), 'line one\n\nline three');
      assert.equal(await page.locator('#ref').getAttribute('href'), '#%D1%81%D0%BD%D0%BE%D1%81%D0%BA%D0%B0');
      assert.equal(await page.locator('#сноска').getAttribute('role'), 'doc-footnote');
      assert.equal(await page.locator('#back').getAttribute('href'), '#ref');
      assert.equal(await page.locator('#legacy-ref').getAttribute('href'), '#legacy-note');
      assert.equal(await page.locator('#legacy-note').textContent(), 'Legacy note');
      assert.equal(await page.locator('#external').getAttribute('href'), site + '/related?one=1&two=2#term');
      assert.equal(await page.locator('#outside-link').getAttribute('href'), fixtureUrl + '#outside');
      assert.equal(await page.locator('#invalid-url').getAttribute('href'), null);
      assert.equal(await page.locator('script, style, form, input, img, iframe, [onclick], [style], [src]').count(), 0);
    }

    let downloads = 0;
    page.on('download', () => downloads++);
    for (const [answers, types] of [
      [[null], ['prompt']],
      [['[', ''], ['prompt', 'alert']],
      [['p', ''], ['prompt', 'alert']],
      [['#restricted', ''], ['prompt', 'alert']],
      [['article', null], ['prompt', 'confirm']],
      [['article', '', null], ['prompt', 'confirm', 'prompt']],
      [['article', '', 'pdf', ''], ['prompt', 'confirm', 'prompt', 'alert']],
    ]) {
      await page.goto(fixtureUrl);
      const { seen } = await invoke(page, code, answers, () => page.waitForTimeout(150));
      assert.deepEqual(seen, types);
    }
    assert.equal(downloads, 0, 'Cancellation and invalid input must never download');
    assert.deepEqual(unexpected, [], 'Capture and opening the export must not request resources');
    console.log('PASS: bookmarklet URL, HTML and Markdown downloads, fidelity, cancellation, inert export, no outgoing requests');
  } finally {
    await browser.close();
  }
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
