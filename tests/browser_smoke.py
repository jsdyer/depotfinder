"""Check a mobile and desktop first visit, filters, local data and saved guide."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os
import tempfile
import threading
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass


def main():
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp)/'depotfinder').symlink_to(ROOT/'dist', target_is_directory=True)
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=tmp))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
                for width in (390,1280):
                    ctx=browser.new_context(viewport={'width':width,'height':900})
                    errors=[]
                    page=ctx.new_page()
                    page.on('pageerror',lambda e:errors.append(str(e)))
                    root=f'http://127.0.0.1:{server.server_port}/depotfinder/'
                    page.goto(root)
                    expect(page.locator('#status')).to_contain_text('matching depot listings')
                    assert page.locator('#place').input_value()=='Winnipeg'
                    assert page.locator('.card').count()>0
                    page.get_by_role('button',name='Calgary · Paper and cardboard').click()
                    expect(page.locator('#list')).to_contain_text('North Hill')
                    expect(page.locator('#list')).not_to_contain_text('Manchester')
                    page.locator('#material').select_option('Rechargeable batteries')
                    expect(page.locator('#status')).to_contain_text('No matching listings')
                    page.locator('#clear').click()
                    page.locator('#place').fill('North Hill')
                    expect(page.locator('#list')).to_contain_text('1901')
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                    page.get_by_role('button',name='Brandon · Paint').click()
                    guides=page.locator('#status').inner_text().split(' matching')[0]
                    page.goto(root+'results/brandon-paint-recycling/')
                    assert page.locator('article').count()==int(guides.replace(',', ''))
                    page.goto(root+'?example=brandon-paint-recycling')
                    expect(page.locator('#status')).to_contain_text('matching depot listings')
                    out=ROOT/'browser-checks';out.mkdir(exist_ok=True)
                    page.screenshot(path=str(out/f'{width}.png'))
                    page.goto(root+'results/calgary-cardboard-recycling/')
                    expect(page.locator('h1')).to_contain_text('cardboard')
                    assert page.locator('article').count()>1
                    assert not errors, errors
                    ctx.close()
                browser.close()
        finally:
            server.shutdown()

if __name__=='__main__':
    main()
