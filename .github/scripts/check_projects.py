"""Browser and inventory regression gate for the project registry.
Run from the repository root: python .github/scripts/check_projects.py
Requires Playwright and a locally installed Chrome/Chromium. No external
navigation is performed. Update the inventory deliberately when resources change.
"""
import contextlib
import functools
import http.server
import json
import shutil
import threading
from collections import Counter
from pathlib import Path
from playwright.sync_api import sync_playwright

EXPECTED = json.loads("{\"hrefs\":[\"#top\",\"./\",\"https://github.com/t39s\",\"https://github.com/t39s/2x2\",\"https://github.com/t39s/dev-sandbox/blob/main/FPF_readme.md\",\"https://github.com/t39s/dev-sandbox/blob/main/HCD_Explorer_TOC_v2_ru.html\",\"https://github.com/t39s/dev-sandbox/blob/main/d23e/nature-edu_en-ru.md\",\"https://github.com/t39s/dev-sandbox/blob/main/en-ru-reader/SKILL.md\",\"https://github.com/t39s/dev-sandbox/blob/main/loto-5-iz-35.html\",\"https://github.com/t39s/dev-sandbox/blob/main/random-5-of-35.html\",\"https://github.com/t39s/dev-sandbox/blob/main/ttVideo/SKILL.md\",\"https://github.com/t39s/dev-sandbox/tree/main/2x2_templates_lang\",\"https://github.com/t39s/dev-sandbox/tree/main/ai_capab_lim_ru\",\"https://github.com/t39s/dev-sandbox/tree/main/api-first-step\",\"https://github.com/t39s/dev-sandbox/tree/main/article-saver\",\"https://github.com/t39s/dev-sandbox/tree/main/bicycle_configuration_example_1.0.0\",\"https://github.com/t39s/dev-sandbox/tree/main/c07a\",\"https://github.com/t39s/dev-sandbox/tree/main/china-smash-rally-10\",\"https://github.com/t39s/dev-sandbox/tree/main/en-ru-reader\",\"https://github.com/t39s/dev-sandbox/tree/main/english\",\"https://github.com/t39s/dev-sandbox/tree/main/human-agency\",\"https://github.com/t39s/dev-sandbox/tree/main/interval-lab\",\"https://github.com/t39s/dev-sandbox/tree/main/liquid-glass\",\"https://github.com/t39s/dev-sandbox/tree/main/metronome\",\"https://github.com/t39s/dev-sandbox/tree/main/projects\",\"https://github.com/t39s/dev-sandbox/tree/main/random_playlist_youtube\",\"https://github.com/t39s/dev-sandbox/tree/main/random_timer\",\"https://github.com/t39s/dev-sandbox/tree/main/s88t\",\"https://github.com/t39s/dev-sandbox/tree/main/sidesteps-copy\",\"https://github.com/t39s/dev-sandbox/tree/main/sidesteps-replay/interval-timer/attempt-01\",\"https://github.com/t39s/dev-sandbox/tree/main/sidesteps-replay/repetition-counter/attempt-01\",\"https://github.com/t39s/dev-sandbox/tree/main/sidesteps-replay/side-steps/template-v0.3\",\"https://github.com/t39s/dev-sandbox/tree/main/test_003\",\"https://github.com/t39s/dev-sandbox/tree/main/ttVideo\",\"https://github.com/t39s/dev-sandbox/tree/main/ttt\",\"https://github.com/t39s/dev-sandbox/tree/main/ttt3d\",\"https://github.com/t39s/dev-sandbox/tree/main/ttt4x4\",\"https://github.com/t39s/dev-ttscore\",\"https://github.com/t39s/game15\",\"https://github.com/t39s/sidesteps\",\"https://github.com/t39s/ttscore\",\"https://t39s.github.io/2x2/index.htm\",\"https://t39s.github.io/dev-sandbox/2x2_templates_lang/\",\"https://t39s.github.io/dev-sandbox/HCD_Explorer_TOC.html\",\"https://t39s.github.io/dev-sandbox/HCD_Explorer_TOC_v2.html\",\"https://t39s.github.io/dev-sandbox/HCD_Explorer_TOC_v2_ru.html\",\"https://t39s.github.io/dev-sandbox/ai_capab_lim/\",\"https://t39s.github.io/dev-sandbox/ai_capab_lim_ru/\",\"https://t39s.github.io/dev-sandbox/api-first-step/\",\"https://t39s.github.io/dev-sandbox/article-saver/\",\"https://t39s.github.io/dev-sandbox/c07a/\",\"https://t39s.github.io/dev-sandbox/china-smash-rally-10/\",\"https://t39s.github.io/dev-sandbox/companion/\",\"https://t39s.github.io/dev-sandbox/game15/\",\"https://t39s.github.io/dev-sandbox/interval-lab-2/\",\"https://t39s.github.io/dev-sandbox/interval-lab-migration-preview/\",\"https://t39s.github.io/dev-sandbox/interval-lab/\",\"https://t39s.github.io/dev-sandbox/liquid-glass/\",\"https://t39s.github.io/dev-sandbox/loto-5-iz-35.html\",\"https://t39s.github.io/dev-sandbox/metronome/\",\"https://t39s.github.io/dev-sandbox/random-5-of-35.html\",\"https://t39s.github.io/dev-sandbox/random_playlist_youtube/\",\"https://t39s.github.io/dev-sandbox/random_playlist_youtube/random_playlist_youtube_0.4.1.html\",\"https://t39s.github.io/dev-sandbox/random_timer/\",\"https://t39s.github.io/dev-sandbox/s88t/\",\"https://t39s.github.io/dev-sandbox/sidesteps-copy/\",\"https://t39s.github.io/dev-sandbox/sidesteps-replay/interval-timer/attempt-01/\",\"https://t39s.github.io/dev-sandbox/sidesteps-replay/repetition-counter/attempt-01/\",\"https://t39s.github.io/dev-sandbox/sidesteps-replay/side-steps/template-v0.3/\",\"https://t39s.github.io/dev-sandbox/test_003/\",\"https://t39s.github.io/dev-sandbox/tts5/\",\"https://t39s.github.io/dev-sandbox/tts_v5v11/\",\"https://t39s.github.io/dev-sandbox/ttt/\",\"https://t39s.github.io/dev-sandbox/ttt3d/\",\"https://t39s.github.io/dev-sandbox/ttt4x4/\",\"https://t39s.github.io/game15/\",\"https://t39s.github.io/game15/trainer.html\",\"https://t39s.github.io/sidesteps/\",\"https://t39s.github.io/ttscore/\",\"https://t39s.github.io/dev-sandbox/pomodoro/\",\"https://github.com/t39s/dev-sandbox/tree/main/pomodoro\",\"https://t39s.github.io/dev-sandbox/mp3-folder-player/current/mp3-folder-player.v0.4.1.html\",\"https://github.com/t39s/dev-sandbox/tree/main/mp3-folder-player\",\"https://t39s.github.io/dev-sandbox/double-pendulum/\",\"https://github.com/t39s/dev-sandbox/tree/main/double-pendulum\",\"https://t39s.github.io/dev-sandbox/hello-world/\",\"https://github.com/t39s/dev-sandbox/tree/main/hello-world\"],\"ids\":[\"2x2\",\"ai-course\",\"ai-tutor\",\"api\",\"article-saver\",\"bicycle\",\"china-technique\",\"china-training\",\"en-ru-reader\",\"english\",\"fpf\",\"game15\",\"glass\",\"hcd\",\"human-agency\",\"interval-lab\",\"interval-timer\",\"loto\",\"metronome\",\"playlist\",\"rally10\",\"random-timer\",\"registry\",\"repetition-counter\",\"sidesteps\",\"sidesteps-copy\",\"sidesteps-template\",\"test003\",\"ttscore\",\"ttt\",\"ttt3d\",\"ttt4\",\"ttvideo\",\"pomodoro\",\"mp3-folder-player\",\"double-pendulum\",\"hello-world\"],\"titles\":[\"2×2 · Устный счёт\",\"3D Крестики-нолики\",\"5 из 35\",\"Article Saver\",\"First Principles Framework\",\"Game15 · Пятнадцать\",\"HCD Explorer\",\"Human Agency in the AI Era\",\"Interval Lab\",\"Liquid Glass\",\"Random Playlist YouTube\",\"SideSteps · История копии\",\"SideSteps · Шаблон 0.3\",\"en-ru-reader\",\"sidesteps\",\"ttScore\",\"ttVideo\",\"Английский для взрослых\",\"Велосипед «Будни»\",\"Возможности и ограничения ИИ\",\"ИИ-репетитор и активное обучение\",\"Крестики-нолики\",\"Крестики-нолики 4×4\",\"Метроном\",\"Первый запрос к API\",\"Разбор розыгрыша № 10\",\"Реестр проектов\",\"Случайный таймер\",\"Список файлов · test_003\",\"Счётчик повторов\",\"Таймер интервалов\",\"Техника и тактика настольного тенниса в КНР\",\"Тренировочный процесс в Китае\",\"Pomodoro Lite\",\"MP3 Folder Player\",\"Двойной маятник\",\"Hello World\"],\"summaries\":[\"Вариант крестиков-ноликов на увеличенном поле.\",\"Веб-отчёт об итерациях воссоздания приложения sidesteps.\",\"Веб-публикация материала об обучении технике и тактике настольного тенниса.\",\"Головоломка с фазами Луны, решатель и тренажёр навыков.\",\"Две реализации: лототрон и генератор случайных чисел.\",\"Демонстрация эффекта полупрозрачного стекла в веб-интерфейсе.\",\"Закладка Safari для сохранения доступного текста статьи в HTML или Markdown.\",\"Замеры времени приставных шагов, история тренировок и личный прогресс.\",\"Заметки об изучении английского, структуре языка, существительных и глаголах.\",\"Звуковой сигнал после случайной паузы из заданного диапазона.\",\"Интерактивное оглавление HCD с несколькими представлениями, включая русскую версию.\",\"Исследовательский проект о развитии человеческой агентности в эпоху AI. S01 завершена; эксперимент не запущен.\",\"Классическая игра на поле 3×3.\",\"Комплект для настольного тенниса: счётчик, командные встречи и Live.\",\"Метроном с регулировкой темпа и звуковым тактом.\",\"Мобильная версия статьи Сергея Астахова с оглавлением и карточками упражнений.\",\"Объёмный вариант крестиков-ноликов.\",\"Параллельное чтение исследования о сравнении ИИ-репетитора с занятиями в аудитории.\",\"Предшественник sidesteps. Основная страница служит для переноса истории.\",\"Прототип отдельного счётчика в серии SideSteps Replay.\",\"Прототип отдельного таймера в серии SideSteps Replay.\",\"Русская адаптация курса Anthropic с уроками, тестом и переводами расшифровок.\",\"Случайный выбор видео из плейлиста YouTube.\",\"Собирает видео партии по настольному теннису со счётом. Кандидат 0.2.0.\",\"Создаёт интерактивный англо-русский текст для чтения на iPhone. Версия 0.1.0.\",\"Справочный материал по FPF в репозитории песочницы.\",\"Страница разбора одного розыгрыша China Smash 2026.\",\"Тренажёр устного счёта с уровнями и загрузкой наборов заданий.\",\"Указатель проектов GitHub с поиском и фильтрами.\",\"Учебная страница о первом запросе к API.\",\"Учебный пример управления конфигурацией в GitHub с ветками, изменениями и проверками совместимости.\",\"Эксперимент со списком страниц и выбором фона.\",\"Экспериментальный интерфейс замера времени приставных шагов.\",\"Таймер для работы и перерывов с голосовыми подсказками. Версия 0.2.1.\",\"Воспроизводит MP3 из выбранной папки. Версия 0.4.1.\",\"Интерактивная модель с настройкой углов, длин стержней и масс грузов. Версия 0.1.2.\",\"Демонстрация встроенного видео с полётом птицы над городом.\"]}")
ROOT = Path(__file__).resolve().parents[2]
CHROME = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
assert CHROME, "Chrome/Chromium required"
KEY = "t39s.projects.pins.v1"

class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

@contextlib.contextmanager
def serve():
    handler = functools.partial(Handler, directory=str(ROOT / "projects"))
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            thread.join()

def check_equal(actual, expected, label):
    assert actual == expected, f"{label}: {actual!r} != {expected!r}"

def resource(page, ident):
    return page.locator(f'li[data-id="{ident}"]')

def count(page, n):
    check_equal(page.locator("#result-count").inner_text(), f"{n} из 37 ресурсов", "result count")

def reset(page):
    page.locator("#reset").click()
    count(page, 37)
    assert page.locator("#search").evaluate("(el) => el === document.activeElement")

def visible(page, ident):
    assert resource(page, ident).is_visible(), ident

def hidden(page, ident):
    assert not resource(page, ident).is_visible(), ident

def check_repository_accents(page):
    # Only the four standalone projects are highlighted; compare the geometry
    # to the same page without the new classes, not to an approximate mockup.
    for width in (320, 360, 390, 430, 768, 1280):
        page.set_viewport_size({"width":width,"height":900})
        result = page.evaluate("""() => {
            const cards = [...document.querySelectorAll('#catalog article.project')];
            const highlighted = cards.filter(a => a.classList.contains('own-repository'));
            const ids = highlighted.map(a => a.closest('li[data-id]').dataset.id).sort();
            const accent = 'rgb(164, 82, 48)';
            for (const a of cards) {
                const marked = highlighted.includes(a);
                const name = a.querySelector(':scope > .project-content > .meta > span:last-child');
                const stripe = getComputedStyle(a,'::before');
                const meta = getComputedStyle(name);
                if (marked) {
                    if (!name.classList.contains('repository-name') || meta.color !== accent ||
                        Number(meta.fontWeight) < 700 || stripe.borderLeftColor !== accent ||
                        stripe.borderLeftWidth !== '5px' || stripe.pointerEvents !== 'none')
                        throw Error('Invalid repository accent: '+name.textContent);
                } else if (name.classList.contains('repository-name') || meta.color === accent ||
                           stripe.borderLeftColor === accent) {
                    throw Error('Unexpected repository accent: '+name.textContent);
                }
            }
            const geometry = () => cards.map(a => {
                const r=a.getBoundingClientRect();
                return [r.x,r.y,r.width,r.height,getComputedStyle(a).backgroundColor];
            });
            const before=geometry();
            const panel=getComputedStyle(document.querySelector('#controls')).backgroundColor;
            for (const a of highlighted) a.classList.remove('own-repository');
            const unchanged=JSON.stringify(before)===JSON.stringify(geometry());
            for (const a of highlighted) a.classList.add('own-repository');
            return {ids,unchanged,panel};
        }""")
        check_equal(result["ids"], ["2x2","game15","sidesteps","ttscore"], "standalone repositories")
        assert result["unchanged"], f"Card geometry/background changed at {width}"
        check_equal(result["panel"], "rgb(230, 229, 219)", "search panel background")
        print(f"REPOSITORY ACCENTS width={width}: 4 highlighted, geometry and backgrounds unchanged")
    page.set_viewport_size({"width":390,"height":844})


def check_favorite_layout(page):
    # Compare with the former in-flow button layout, reconstructed in the
    # same browser and viewport; no change to inventory or content.
    for width in (320, 360, 390, 430):
        page.set_viewport_size({"width":width,"height":900})
        page.reload()
        result = page.evaluate("""() => {
            const articles = [...document.querySelectorAll('#catalog > li > article')];
            const before = articles.map(a => a.getBoundingClientRect().height);
            for (const a of articles) {
                const b = a.querySelector(':scope > .pin');
                const r = b.getBoundingClientRect(), c = a.getBoundingClientRect();
                if (r.width < 44 || r.height < 44 || r.right > c.right || r.top < c.top ||
                    c.right-r.right > 8 || r.top-c.top > 8)
                    throw Error('Favorite touch target/position: '+a.querySelector('h3').textContent);
                for (const item of a.querySelectorAll(':scope > .project-content > :is(.meta,h3)')) {
                    const range = document.createRange();
                    range.selectNodeContents(item);
                    for (const t of range.getClientRects()) {
                        if (t.width && t.height && t.left < r.right && t.right > r.left &&
                            t.top < r.bottom && t.bottom > r.top)
                            throw Error('Favorite overlaps text: '+a.querySelector('h3').textContent);
                    }
                }
            }
            const style = document.createElement('style');
            style.textContent = '.pin {position:static;display:inline-block;width:auto;height:auto;min-height:44px;padding:6px 9px;border:1px solid var(--line);border-radius:8px;background:var(--tile);align-self:flex-start;margin-top:5px;font:inherit;font-size:.8rem;color:var(--ink)}';
            document.head.append(style);
            for (const a of articles) {
                const b = a.querySelector(':scope > .pin');
                const after = a.querySelector(':scope > .project-details') || a.querySelector(':scope > .actions');
                after.after(b);
                b.textContent = 'Закрепить';
            }
            return articles.map((a,i)=>Math.round((a.getBoundingClientRect().height-before[i])*10)/10);
        }""")
        assert min(result) > 0, f"Card not more compact at {width}: {result}"
        print(f"COMPACTNESS width={width}: all {len(result)} root cards shorter; savings min={min(result)} max={max(result)} mean={sum(result)/len(result):.1f} CSS px")
    page.set_viewport_size({"width":390,"height":844})
    page.reload()


def favorites(page, n):
    check_equal(page.locator("#favorite-count").inner_text(), f"({n})", "favorite count")


def check_search_and_counter_layout(page):
    # Compare against the actual 0.2.3 control markup/layout reconstructed
    # in the same viewport. Test the maximum possible counter (24).
    for width in (320, 360, 390, 430, 768, 1280):
        page.set_viewport_size({"width":width,"height":900})
        result = page.evaluate("""() => {
            const panel=document.querySelector('#controls');
            const bottom=panel.querySelector('.control-bottom');
            const label=bottom.querySelector('.pinned-filter');
            const checkbox=label.querySelector('input');
            const reset=bottom.querySelector('#reset');
            const search=panel.querySelector('#search');
            const clear=panel.querySelector('#clear-search');
            const counter=panel.querySelector('#favorite-count');
            const box=e=>e.getBoundingClientRect();
            const height=()=>box(panel).height;
            const oldText=counter.textContent;
            counter.textContent='(24)';
            search.value='a long search query';
            search.dispatchEvent(new Event('input'));
            counter.textContent='(24)';
            const current=height(), r=box(clear), input=box(search);
            const fits=r.width>=44 && r.height>=44 && r.left>=input.left &&
                r.right<=input.right && r.top>=input.top && r.bottom<=input.bottom &&
                parseFloat(getComputedStyle(search).paddingRight)>=r.width &&
                box(label).right<=box(reset).left && box(reset).right<=box(panel).right &&
                box(label).bottom<=box(bottom).bottom && label.scrollWidth<=label.clientWidth+1;
            const plain=()=>[label,...label.querySelectorAll('span')].every(e=>getComputedStyle(e).textDecorationLine==='none');
            const normal=plain();
            checkbox.checked=true;
            const checked=plain();
            checkbox.checked=false;
            const saved=counter.parentElement.innerHTML;
            counter.parentElement.textContent='Только избранное';
            clear.hidden=true;
            bottom.style.flexWrap='wrap';
            label.style.minWidth='auto';
            checkbox.style.flex='0 1 auto';
            reset.style.flex='0 1 auto';
            search.style.paddingRight='13px';
            const previous=height();
            return {current,previous,fits,normal,checked};
        }""")
        assert result["fits"], f"Control overflow or undersized clear target at {width}: {result}"
        assert result["normal"] and result["checked"], f"Checkbox text decoration at {width}"
        assert result["current"] <= result["previous"], f"Panel height increased at {width}: {result}"
        print(f"CONTROLS width={width}: height {result['previous']} -> {result['current']} CSS px; no strike-through; clear target >=44")
        page.reload()
    page.set_viewport_size({"width":390,"height":844})


def check_clear_and_favorites(page):
    search=page.locator("#search")
    clear=page.get_by_role("button", name="Очистить поиск")
    only=page.locator("#only-pinned")
    favorites(page,0)
    assert page.locator("#clear-search").is_hidden()
    resource(page,"ttscore").locator(".pin").click()
    favorites(page,1)
    resource(page,"game15").locator(".pin").click()
    favorites(page,2)
    page.locator("#domain").select_option("sport")
    page.locator("#type").select_option("app")
    only.check()
    search.fill("несуществующий запрос")
    count(page,0)
    favorites(page,2)
    assert clear.is_visible()
    clear.click()
    assert search.input_value()==""
    assert search.evaluate("(el)=>el===document.activeElement")
    assert page.locator("#clear-search").is_hidden()
    assert page.locator("#domain").input_value()=="sport"
    assert page.locator("#type").input_value()=="app"
    assert only.is_checked()
    count(page,1)
    favorites(page,2)
    search.fill(" ")
    assert clear.is_visible()
    clear.focus()
    page.keyboard.press("Enter")
    assert search.input_value()==""
    assert page.locator("#clear-search").is_hidden()
    search.fill("теннис")
    search.press("Escape")
    assert search.input_value()==""
    assert page.locator("#clear-search").is_hidden()
    search.fill("теннис")
    reset(page)
    assert page.locator("#clear-search").is_hidden()
    favorites(page,2)
    page.reload()
    favorites(page,2)
    resource(page,"ttscore").locator(".pin").click()
    favorites(page,1)
    resource(page,"game15").locator(".pin").click()
    favorites(page,0)
    count(page, 37)


def check_default_order(page):
    check_equal(page.locator('#sort-by').input_value(), 'updated', 'default field')
    check_equal(page.locator('#direction').inner_text(), '↓', 'newest first')
    stamps=page.locator('#catalog > li').evaluate_all('items=>items.map(x=>x.dataset.updated)')
    check_equal(stamps,sorted(stamps,reverse=True),'latest changes first')


def check_dates_and_actions(page):
    assert page.locator(".dates").count()==37
    assert page.locator(".direct-code").count()==24
    assert page.locator(".project-details").count()==8
    assert page.locator(".copy-url").count()==30
    assert page.evaluate("""() => [...document.querySelectorAll('li[data-id]')].every(li=>{
        const {created:c,updated:u}=li.dataset, dates=li.querySelector('.dates');
        const times=dates.querySelectorAll('time');
        return c<=u && !dates.textContent.includes('·') &&
          times.length===(c.slice(0,10)===u.slice(0,10)?1:2) &&
          [...times].every((t,i)=>t.dateTime===(i?u:c)+'+04:00');
    })""")
    for width in (320,375,390):
        page.set_viewport_size({"width":width,"height":812})
        assert page.evaluate("""() => {
            const box=e=>e.getBoundingClientRect();
            return [...document.querySelectorAll('.direct-code')].every(a=>{
                const row=a.parentElement;
                return !a.offsetWidth || (Math.abs(box(row).right-box(a).right)<1 &&
                    Math.abs(box(row.firstElementChild).top-box(a).top)<1);
            }) && [...document.querySelectorAll('.dates')].every(d=>
                !d.offsetWidth || box(d.firstElementChild).top===box(d.lastElementChild).top);
        }"""), width
    for field in ('created','updated'):
        page.locator('#sort-by').select_option(field)
        for reverse in (True,False):
            stamps=page.locator('#catalog > li').evaluate_all('(items,key)=>items.map(x=>x.dataset[key])',field)
            check_equal(stamps,sorted(stamps,reverse=reverse),'date order')
            page.locator('#direction').click()
    page.locator('#sort-by').select_option('created')
    page.locator('#direction').click()
    page.locator('#reset').click()
    check_default_order(page)
    page.evaluate("Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText: async url=>{window.copied=url}}})")
    card=resource(page,'double-pendulum')
    card.locator('.copy-url').click()
    check_equal(page.evaluate('window.copied'),card.locator('a.primary').evaluate('a=>a.href'),'copy URL')
    assert card.locator('.copy-url.done').count()==1
    page.reload()


def main(url):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=CHROME, headless=True)
        try:
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            ctx.route("**/*", lambda route: route.continue_() if route.request.url.startswith(url) else route.abort())
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(url)
            count(page, 37)
            inventory = page.evaluate("""() => ({
                hrefs:[...document.querySelectorAll('a[href]')].map(e=>e.getAttribute('href')),
                ids:[...document.querySelectorAll('li[data-id]')].map(e=>e.dataset.id),
                titles:[...document.querySelectorAll('#catalog h3')].map(e=>e.textContent),
                summaries:[...document.querySelectorAll('#catalog .summary')].map(e=>e.textContent)
            })""")
            for key, items in EXPECTED.items():
                check_equal(Counter(inventory[key]), Counter(items), "inventory "+key)
            assert all(h.startswith("https://") or h in ("./", "#top") for h in inventory["hrefs"])
            assert page.locator("#catalog a:not([aria-label])").count() == 0
            assert page.locator("script[src]").count() == 0
            assert page.locator("iframe, object, embed").count() == 0
            assert page.locator("#catalog > li").count() == 30
            check_default_order(page)
            page.locator('#sort-by').select_option('rank')
            check_equal(page.locator("#catalog > li").first.get_attribute("data-id"), "sidesteps", "rank order")
            reset(page)
            for width in (320, 360, 390, 430, 768, 1280):
                page.set_viewport_size({"width":width,"height":900})
                assert page.evaluate("innerWidth") == width, f"viewport expanded beyond {width}"
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"horizontal overflow: {width}"
            check_dates_and_actions(page)
            check_repository_accents(page)
            check_favorite_layout(page)
            check_search_and_counter_layout(page)
            check_clear_and_favorites(page)
            count(page, 37)
            assert page.locator("#catalog > li > article > .pin > svg").count() == 30
            assert page.locator(".pinned-filter > svg[aria-hidden=true]").count() == 1
            assert page.get_by_role("checkbox", name="Только избранное").count() == 1
            for q, n, ids in (
                ("настольный теннис",5,("ttscore","rally10","ttvideo","china-training","china-technique")),
                ("настольного тенниса",5,("ttscore","ttvideo")),
                ("пятнашки",1,("game15",)),
                ("2x2",1,("2x2",)),
                ("приставными шагами",3,("sidesteps","sidesteps-template")),
                ("companion",1,("ttscore",)),
                ("помодоро",1,("pomodoro",)),
                ("mp3",1,("mp3-folder-player",)),
                ("маятник",1,("double-pendulum",)),
                ("hello world",1,("hello-world",)),
                ("таймер",4,("pomodoro","random-timer","interval-timer","interval-lab")),
                ("ttvideo",1,("ttvideo",)),
                ("human agency",1,("human-agency",)),
                ("zero world",1,("human-agency",)),
                ("параллельный перевод",1,("en-ru-reader",)),
                ("код",0,()),
                ("неттакогоресурса",0,()),
            ):
                page.locator("#search").fill(q)
                count(page,n)
                for ident in ids:
                    visible(page,ident)
                check_equal(page.locator("#empty").is_visible(), n==0, "empty state")
            page.locator("#search").fill("таймер")
            note=resource(page,"sidesteps").locator(".context-note")
            assert note.is_visible()
            assert resource(page,"sidesteps").locator(".family").get_attribute("open") is not None
            reset(page)
            assert not note.is_visible()
            assert resource(page,"sidesteps").locator(".family").get_attribute("open") is None
            page.locator("#domain").select_option("sport")
            page.locator("#type").select_option("experiment")
            count(page,5)
            visible(page,"sidesteps")
            assert note.is_visible()
            visible(page,"interval-timer")
            hidden(page,"random-timer")
            reset(page)
            # Keyboard operation and native disclosure, plus touch target dimensions.
            root=resource(page,"ttscore")
            link=root.locator(":scope > article > .actions a")
            assert link.bounding_box()["height"] >= 44
            details=root.locator(".project-details")
            details.locator("summary").focus()
            page.keyboard.press("Enter")
            assert details.get_attribute("open") is not None
            page.keyboard.press("Enter")
            assert details.get_attribute("open") is None
            pin=root.locator(".pin")
            assert pin.get_attribute("aria-label") == "Избранное — ttScore"
            assert pin.get_attribute("aria-pressed") == "false"
            assert pin.locator("svg").evaluate("(el) => getComputedStyle(el).fill") == "none"
            pin.focus()
            page.keyboard.press("Space")
            assert pin.get_attribute("aria-pressed") == "true"
            assert pin.locator("svg").evaluate("(el) => getComputedStyle(el).fill") != "none"
            assert pin.get_attribute("aria-label") == "Избранное — ttScore"
            check_default_order(page)
            page.locator('#sort-by').select_option('rank')
            check_equal(page.locator("#catalog > li").first.get_attribute("data-id"), "ttscore","pin order")
            page.reload()
            check_default_order(page)
            assert root.locator(".pin").get_attribute("aria-pressed") == "true"
            page.locator("#only-pinned").check()
            count(page,1)
            hidden(page,"sidesteps")
            root.locator(".pin").click()
            count(page,0)
            reset(page)
            check_equal(page.evaluate(f"JSON.parse(localStorage.getItem('{KEY}'))"),[],"unpinned persistence")
            check_equal(errors,[],"uncaught browser errors")
            ctx.close()
            # Storage failure must degrade gracefully; filtering and session pins still work.
            ctx=browser.new_context()
            ctx.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new DOMException('Denied','SecurityError')}})")
            page=ctx.new_page()
            page.goto(url)
            assert page.locator("#storage-note").is_visible()
            resource(page,"ttscore").locator(".pin").click()
            assert resource(page,"ttscore").locator(".pin").get_attribute("aria-pressed")=="true"
            favorites(page,1)
            page.locator("#search").fill("пятнашки")
            count(page,1)
            ctx.close()
            # Progressive enhancement: links, related resources and disclosure work without JS.
            ctx=browser.new_context(java_script_enabled=False)
            page=ctx.new_page()
            page.goto(url)
            assert page.locator("#controls").is_hidden()
            assert page.locator("#catalog .pin:visible").count() == 0
            check_equal(page.locator("#catalog a[href]").count(),85,"no-JS links")
            resource(page,"sidesteps").locator(".family > summary").click()
            visible(page,"interval-timer")
            ctx.close()
        finally:
            browser.close()

if __name__ == "__main__":
    with serve() as url:
        main(url)
    print("PASS: project inventory, browser search/filter/context/reset, mobile widths, keyboard disclosure, local pins, favorite stars, compactness, clear search, live favorites count, panel height, storage failure, no-JS links")
