"""Run with uv run --with playwright==1.58.0 tests/check_explainer.py."""
from pathlib import Path
from playwright.sync_api import sync_playwright

url = (Path(__file__).resolve().parents[1] / 'submission/explainer/index.html').as_uri()
with sync_playwright() as p:
    browser = p.chromium.launch()
    for width in (1280, 390, 320):
        page = browser.new_page(viewport={'width':width,'height':840}, has_touch=True, offline=True)
        errors = []
        page.on('pageerror', lambda exc: errors.append(str(exc)))
        page.goto(url)
        page.wait_for_selector('circle[stroke]')
        assert page.locator('tbody tr').count() == 8
        assert page.locator('#plot polyline').count() == 2
        assert page.locator('#scores').is_hidden()
        assert not page.locator('[data-series=logistic]').count()
        assert page.locator('#advantage').is_hidden()
        slider = page.locator('input').first
        v = slider.input_value()
        slider.press('ArrowUp')
        assert int(slider.input_value()) == int(v)+1
        point = page.locator('circle[stroke]').first.bounding_box()
        page.touchscreen.tap(point['x']+8,point['y']-12)
        assert int(slider.input_value()) > int(v)+1
        page.click('#reset')
        assert slider.input_value() == v
        page.click('#go')
        assert page.locator('tbody tr').count() == 36
        assert page.locator('#plot polyline').count() == 4
        assert page.locator('[data-series=logistic]').count()==1
        assert page.locator('tr.excluded').count()==2
        assert '26 scored' in page.locator('#count').inner_text()
        for state in ('result','play'):
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            if width>320:
                page.screenshot(path=f'/tmp/forecast-{width}-{state}.png',full_page=True)
            page.click('#go')
        page.select_option('#size','1B')
        page.select_option('#task','mmlu_high_school_government_and_politics')
        assert page.locator('tbody tr').count()==6
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        if width==1280:
            results=page.evaluate("""() => {
              let wins=0,targets=0;
              for(const s of size.options)for(const t of task.options){
                size.value=s.value;task.value=t.value;start();reveal();
                const indices=steps.slice(cut).flatMap((v,i)=>s.value==='300M'&&[11250,22500].includes(v)?[]:[i]);
                targets+=indices.length;
                if(indices.length!==matched.length)throw Error('coverage');
                const expected=[truth.slice(cut).map(()=>truth[cut-1]),neural,lc,logistic].map(arr=>
                  (indices.reduce((e,i)=>e+Math.abs(arr[i]-truth[cut+i]),0)*100/indices.length).toFixed(2)+' pp');
                const got=[...document.querySelectorAll('#scores strong')].map(el=>el.textContent);
                if(String(expected)!==String(got))throw Error(s.value+t.value);
                wins++;
              }
              return [wins,targets];
            }""")
            assert results == [396,8778]
        assert not errors, errors
        print(width, 'passed')
        page.close()
    browser.close()
