"""Run with uv run --with playwright==1.58.0 tests/check_explainer.py."""
import csv
import gzip
import json
from pathlib import Path
from statistics import mean

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OFFLINE = ROOT / 'submission/explainer/index.html'
SPACE = ROOT / 'submission/space/challenge.html'
assert OFFLINE.read_bytes().replace(b'href="../space/index.html"', b'href="index.html"') == SPACE.read_bytes()
with gzip.open(ROOT / 'c4-series/evidence/prior/300M-neural.json.gz') as f:
    series = json.load(f)['tasks']
with (ROOT / 'submission/open-artifact/data/paired.csv').open() as f:
    paired = list(csv.DictReader(f))
with (ROOT / 'logistic/evidence/task_mae.csv').open() as f:
    errors_by_task = list(csv.DictReader(f))


def fits(page):
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert page.evaluate("""() => [...document.querySelectorAll('dialog[open]')]
        .every(el => el.scrollWidth <= el.clientWidth + 1)""")


def check_guide(page):
    chart = page.locator('#pairedPlot')
    page.wait_for_selector('#pairedPlot polyline')
    assert page.locator('#lab').is_hidden()
    assert page.locator('#shared').inner_text() == '31.75%'
    assert chart.get_attribute('aria-valuemax') == '8'
    chart.press('Home')
    assert page.inner_text('#currentStep') == 'Step 1,250'
    chart.press('ArrowRight')
    assert page.inner_text('#currentStep') == 'Step 2,500'
    chart.press('End')
    assert page.inner_text('#currentStep') == 'Step 10,000'
    rect = chart.bounding_box()
    page.touchscreen.tap(rect['x'] + 38, rect['y'] + 45)
    assert page.inner_text('#currentStep') == 'Step 1,250'
    page.mouse.move(rect['x'] + rect['width'] - 14, rect['y'] + 45)
    assert page.inner_text('#currentStep') == 'Step 10,000'
    assert page.inner_text('#logicAcc') == page.inner_text('#hellaAcc') == '31.75%'
    page.click('#dataOpen')
    assert page.locator('#pairTable tbody tr').count() == 8
    assert not page.locator('#table').is_visible()
    fits(page)
    page.keyboard.press('Escape')
    assert page.locator('#dataOpen').evaluate('el => el === document.activeElement')

    def lengths():
        return chart.locator('polyline').evaluate_all('lines => lines.map(line => line.points.length)')

    means = []
    for key in ('hellaswag', 'mmlu_formal_logic'):
        rows = [r for r in paired if r['task'] == key and r['size'] == '300M']
        assert [int(r['step']) for r in rows] == list(range(11250, 45001, 1250))
        means.append(100 * mean(float(r['acc_raw']) for r in rows))
    for answer in (1, 2, 0):
        assert lengths() == [8, 8]
        assert not page.inner_text('#outcomeTitle')
        page.locator(f'[data-pick="{answer}"]').press('Enter')
        assert lengths() == [36, 36]
        assert page.inner_text('#feedback').lower().startswith('you chose' if answer else 'you got it')
        assert page.inner_text('#hellaMean') == f'{means[0]:.2f}%'
        assert page.inner_text('#logicMean') == f'{means[1]:.2f}%'
        assert f'{means[0] - means[1]:.2f} percentage points' in page.inner_text('#outcomeTitle')
        assert chart.get_attribute('aria-valuemax') == '36'
        fits(page)
        if answer:
            page.click('#again')
            assert page.locator('#pairTable tbody tr').count() == 8
            assert page.locator('[data-pick="0"]').evaluate('el => el === document.activeElement')
    page.click('#dataOpen')
    assert page.locator('#pairTable tbody tr').count() == 36
    for idx, key in enumerate(('hellaswag', 'mmlu_formal_logic'), 2):
        values = page.locator(f'#pairTable tbody td:nth-child({idx})').all_inner_texts()
        assert values == [f'{v:.2%}' for v in series[key]['accuracies']]
    page.click('#values .close')
    page.click('#openWords')
    fits(page)
    assert 'synthetic' in page.inner_text('#wordDemo').lower()
    slider = page.locator('#variation')
    for key, expected in [('Home', [1.0] * 6), ('End', [.1, 1.9, .1, .1, 1.9, 1.9])]:
        slider.press(key)
        values = list(map(float, page.locator('#wordRows .strip span').all_inner_texts()))
        assert values[:6] == [1.0] * 6 and values[6:] == expected
        assert mean(values[:6]) == mean(values[6:]) == 1
        assert page.locator('.strip-head span').all_inner_texts() == ['Mean loss 1.00'] * 2
    assert '15% to 90%' in page.inner_text('#wordSummary')
    page.click('#wordDemo .solid')
    page.click('#detailsOpen')
    assert '8,778' in page.inner_text('#details')
    fits(page)
    page.keyboard.press('Escape')
    for task in ('mmlu_formal_logic', 'hellaswag'):
        page.click(f'[data-try="{task}"]')
        page.wait_for_selector('#plot polyline')
        assert page.input_value('#size') == '300M' and page.input_value('#task') == task
        assert page.locator('#scores').is_hidden()
        page.click('#compareLink')
        page.wait_for_selector('#outcome')
    page.click('#playLink')
    page.wait_for_selector('#plot circle[stroke]')


def check_game(page):
    assert page.locator('#table tbody tr').count() == 8
    assert page.locator('#plot polyline').count() == 2
    assert page.locator('#scores').is_hidden()
    assert not page.locator('[data-series=logistic]').count()
    assert page.locator('#advantage').is_hidden()
    slider = page.locator('#controls input').first
    v = slider.input_value()
    slider.press('ArrowUp')
    assert int(slider.input_value()) == int(v) + 1
    point = page.locator('#plot circle[stroke]').first.bounding_box()
    page.touchscreen.tap(point['x'] + 8, point['y'] - 12)
    assert int(slider.input_value()) > int(v) + 1
    page.click('#reset')
    assert slider.input_value() == v
    page.click('#go')
    assert page.locator('#table tbody tr').count() == 36
    assert page.locator('#plot polyline').count() == 4
    assert page.locator('[data-series=logistic]').count() == 1
    assert page.locator('#table tr.excluded').count() == 2
    assert '26 scored' in page.inner_text('#count')
    before = page.locator('#scores strong').all_inner_texts()
    page.select_option('#lossChoice', 'mean10')
    after = page.locator('#scores strong').all_inner_texts()
    assert before[:3] == after[:3] and before[3] != after[3]
    assert 'ten validation sets' in page.inner_text('#lossNote')
    page.click('#numbersOpen')
    assert 'Ten-set average' in page.inner_text('#table caption')
    page.keyboard.press('Tab')
    assert page.locator('.tables').evaluate('el => el === document.activeElement')
    if page.viewport_size['width'] == 320:
        page.keyboard.press('ArrowRight')
        page.wait_for_function("document.querySelector('.tables').scrollLeft > 0")
    assert not page.locator('#pairTable').is_visible()
    fits(page)
    page.keyboard.press('Escape')
    page.click('#reset')
    assert page.locator('#scores').is_hidden() and page.locator('#table tbody tr').count() == 8
    page.click('#go')
    page.click('#go')
    assert (page.input_value('#size'), page.input_value('#task')) != ('300M', 'hellaswag')
    page.select_option('#size', '1B')
    page.select_option('#task', 'mmlu_high_school_government_and_politics')
    assert page.locator('#table tbody tr').count() == 6
    fits(page)
    page.click('#mix')
    assert (page.input_value('#size'), page.input_value('#task')) != ('1B', 'mmlu_high_school_government_and_politics')


def check_all_scores(page):
    # Independently compare displayed scores to the per-task export, including both Logistic fits.
    results = page.evaluate("""() => {
      const rows = [];
      for (const s of size.options) for (const t of task.options) {
        size.value = s.value;
        task.value = t.value;
        start();
        const indices = steps.slice(cut).flatMap((v,i) =>
            s.value==='300M' && [11250,22500].includes(v) ? [] : [i]);
        if (indices.length !== matched.length) throw Error('coverage');
        const flat = indices.reduce((err,i) => err + Math.abs(truth[cut-1] - truth[cut+i]), 0);
        for (const method of ['pile', 'mean10']) {
          document.querySelector('#lossChoice').value = method;
          reveal();
          const got = [...document.querySelectorAll('#scores strong')].map(el => el.textContent);
          if (got[0] !== (100*flat/indices.length).toFixed(2)+' pp') throw Error('flat forecast');
          rows.push([s.value, t.value, method, indices.length, ...got.slice(1)]);
        }
      }
      return rows;
    }""")
    expected = []
    for row in errors_by_task:
        for method in ('pile', 'mean10'):
            scores = [f'{float(row[k]):.2f} pp' for k in ('neuneu', 'lcpfn', method)]
            expected.append([row['size'], row['task'], method, int(row['n']), *scores])
    assert sorted(results) == sorted(expected)
    assert len(results) == 2 * 396 and sum(r[3] for r in results) == 2 * 8778


with sync_playwright() as p:
    browser = p.chromium.launch()
    for width, height in ((1280, 780), (820, 800), (390, 844), (320, 740)):
        page = browser.new_page(viewport={'width': width, 'height': height}, has_touch=True, offline=True)
        errors = []
        page.set_default_timeout(4000)
        page.on('pageerror', lambda exc: errors.append(str(exc)))
        page.goto(SPACE.as_uri())
        fits(page)
        check_guide(page)
        check_game(page)
        page.goto(OFFLINE.as_uri() + '#forecast')
        page.wait_for_selector('#plot circle[stroke]')
        assert page.input_value('#task') == 'arc_easy'
        if width == 1280:
            check_all_scores(page)
        page.click('.report')
        page.wait_for_selector('#comparison')
        page.click('.play')
        page.wait_for_selector('#pairedPlot polyline')
        assert not errors, errors
        print(width, 'passed')
        page.close()
    browser.close()
