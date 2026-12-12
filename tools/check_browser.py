"""Exercita a interface real com observações simuladas; não conecta ao broker.

uv run playwright install chromium
uv run python tools/check_browser.py [--real-model] [--screenshot /tmp/cena.png]
"""

import argparse
import asyncio
import json
import struct
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
URL = "http://127.0.0.1:19180"

# A auditoria só é injetada no navegador de teste, nunca na página servida.
AUDIT = """
from pyscript import window
from pyscript.ffi import create_proxy, to_js
from pyscript.js_modules import THREE

def audit_scene():
    p, v = aplicacao.perception, aplicacao.view
    attribute = p.links.geometry.getAttribute("position")
    line_vertices = int(p.links.geometry.drawRange.count) if attribute else 0
    result = {"lines": line_vertices, "geometry": p.links.geometry.uuid, "points_visible": p.points.visible,
              "spheres_visible": bool(p.spheres and p.spheres.visible),
              "calibrated": bool(v.calibrated), "controls": v.controls.enabled,
              "width": v.renderer.domElement.clientWidth}
    if v.calibrated:
        c = v.calibrated
        point = [c.position[i] + 4*c.forward[i] + .2*c.right[i] for i in range(3)]
        result["expected"] = c.project(point, v.container.clientWidth, v.container.clientHeight)
        result["actual"] = v.screen_position(THREE.Vector3.new(*point))
    return to_js(result)

_audit_proxy = create_proxy(audit_scene)
window.__audit_scene = _audit_proxy
"""


def serve():
    import threading

    import uvicorn
    from is_msgs.image_pb2 import ObjectAnnotations

    sys.path.insert(0, str(ROOT))
    from digital_shadow.app import create_app
    from digital_shadow.config import Settings

    class SimulatedWorker:
        def __init__(self, uri, state):
            self.state = state
            self.done = threading.Event()
            self.thread = threading.Thread(target=self.run, daemon=True)

        def start(self):
            self.state.set_broker(True)
            self.thread.start()

        def stop(self):
            self.done.set()
            self.thread.join(timeout=1)

        def run(self):
            tick = 0
            while not self.done.is_set():
                tick += 1
                for topic in self.state.desired_topics():
                    if topic == "Fonte.B":
                        poses = [[(17, (1, 1, 0.25)), (15, (1, 1, 0.75)), (13, (1, 1, 1.25))]]
                    elif topic == "Fonte.C":
                        poses = [[(0, (1, 0, 1))]]
                    else:
                        poses = [
                            [(7, (0, 0, 1.5)), (9, (0, 0, 1)), (11, (0, 0, 0.5))],
                            [(7, (3, 0, 1.5)), (9, (3, 0, 1))],
                            [(7, (5, 0, 1.5))],
                            [(9, (7, 0, 1))],
                        ]
                    payload = ObjectAnnotations()
                    for identifier, pose in enumerate(poses, 1):
                        obj = payload.objects.add(id=identifier)
                        for joint_id, xyz in pose:
                            kp = obj.keypoints.add(id=joint_id)
                            kp.position.x, kp.position.y, kp.position.z = xyz
                            kp.position.x += (tick % 10) * 0.01
                    self.state.record(topic, payload)
                    # Um publicador sem observações intercala vazios no mesmo tópico.
                    self.state.record(topic, ObjectAnnotations())
                self.done.wait(0.1)

    uvicorn.run(
        create_app(Settings(), SimulatedWorker), host="127.0.0.1", port=19180, log_level="error"
    )


async def wait_points(page, count):
    await page.wait_for_function(
        "n => document.getElementById('point-count').textContent === String(n)",
        arg=count,
        timeout=30000,
    )


async def check(args):
    from playwright.async_api import async_playwright

    # Falha em vez de testar acidentalmente um servidor diferente já ativo na porta.
    try:
        urllib.request.urlopen(URL + "/health/live", timeout=1)
    except OSError:
        pass
    else:
        raise RuntimeError("A porta 19180 está ocupada. Encerre o servidor de teste anterior.")
    server = subprocess.Popen([sys.executable, __file__, "--serve"], cwd=ROOT)
    try:
        for _ in range(100):
            if server.poll() is not None:
                raise RuntimeError("Servidor de teste encerrou antes de iniciar.")
            try:
                urllib.request.urlopen(URL + "/health/live", timeout=1)
                break
            except OSError:
                await asyncio.sleep(0.1)
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(
                args=[
                    "--no-sandbox",
                    "--use-angle=swiftshader",
                    "--enable-unsafe-swiftshader",
                ]
            )
            context = await browser.new_context(
                viewport={"width": 1440, "height": 1000}, ignore_https_errors=True
            )
            if not args.real_model:
                raw = json.dumps(
                    {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": []}]}
                ).encode()
                raw += b" " * (-len(raw) % 4)
                glb = (
                    struct.pack("<4sII", b"glTF", 2, 20 + len(raw))
                    + struct.pack("<I4s", len(raw), b"JSON")
                    + raw
                )
                await context.route(
                    "**/static/models/labsea.glb",
                    lambda route: route.fulfill(body=glb, content_type="model/gltf-binary"),
                )
            await context.route(
                "**/cena.py",
                lambda route: route.fulfill(
                    body=(ROOT / "cena.py").read_text() + AUDIT,
                    content_type="text/plain; charset=utf-8",
                ),
            )
            page = await context.new_page()
            errors = []
            requests = []
            page.on(
                "request",
                lambda request: requests.append(request.url) if "/ponto?" in request.url else None,
            )
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on(
                "console",
                lambda message: (
                    errors.append(message.text)
                    if message.type == "error" and "503" not in message.text
                    else None
                ),
            )
            await page.goto(URL)
            await page.wait_for_function(
                "typeof window.__audit_scene === 'function'", timeout=120000
            )
            await wait_points(page, 7)
            await page.wait_for_function(
                "document.querySelector('#laboratorio-status').textContent.includes('carregado')",
                timeout=120000,
            )
            assert (await page.evaluate("window.__audit_scene()"))["lines"] == 6
            geometry = (await page.evaluate("window.__audit_scene()"))["geometry"]
            # Erros HTTP breves preservam o quadro e a recuperação reutiliza buffers.
            await page.route("**/ponto?*", lambda route: route.fulfill(status=503))
            await page.wait_for_timeout(250)
            assert (await page.evaluate("window.__audit_scene()"))["spheres_visible"]
            await page.wait_for_timeout(3100)
            assert not (await page.evaluate("window.__audit_scene()"))["spheres_visible"]
            await page.unroute("**/ponto?*")
            await wait_points(page, 7)
            await page.wait_for_timeout(150)
            requests.clear()
            await page.wait_for_timeout(1000)
            assert len(requests) >= 5, f"Consultas em 1 s: {len(requests)}"
            assert (await page.evaluate("window.__audit_scene()"))["geometry"] == geometry
            assert await page.locator(".camera-label").count() == 7
            await page.locator("#novo-topico").fill("Fonte.B")
            await page.get_by_role("button", name="Adicionar tópico", exact=True).click()
            await wait_points(page, 10)
            assert (await page.evaluate("window.__audit_scene()"))["lines"] == 10
            await page.select_option("#representacao", "pontos")
            assert (await page.evaluate("window.__audit_scene()"))["points_visible"]
            await page.locator("#lista-topicos input[type=color]").first.evaluate(
                "el => {el.value='#ff0000';el.dispatchEvent(new Event('input',{bubbles:true}));el.click();}"
            )
            await page.select_option("#representacao", "esferas")
            assert (await page.evaluate("window.__audit_scene()"))["spheres_visible"]
            await page.locator("#mostrar-conexoes").uncheck()
            await page.locator("#mostrar-conexoes").check()
            for identifier in [1, 2, 3, 4, 7, 8, 9]:
                await page.select_option("#camera-view", str(identifier))
                audit = await page.evaluate("window.__audit_scene()")
                assert audit["calibrated"] and not audit["controls"]
                assert all(abs(a - b) < 1e-6 for a, b in zip(audit["actual"], audit["expected"])), (
                    audit
                )
            await page.select_option("#camera-view", "")
            assert (await page.evaluate("window.__audit_scene()"))["controls"]
            if args.screenshot:
                await page.screenshot(path=args.screenshot)
            await page.click("#toggle-sidebar")
            await page.wait_for_function(
                "document.querySelector('#cena canvas').clientWidth === 1440",
                timeout=30000,
            )
            assert await page.locator("#sidebar").evaluate("el => el.inert")
            assert (await page.evaluate("window.__audit_scene()"))["width"] == 1440
            await page.set_viewport_size({"width": 390, "height": 844})
            await page.click("#toggle-sidebar")
            await page.get_by_role("button", name="Remover tópico Teste.Ponto3D.World3D").click()
            await wait_points(page, 3)
            assert (await page.evaluate("window.__audit_scene()"))["lines"] == 4
            await page.get_by_role("button", name="Remover tópico Fonte.B").click()
            await wait_points(page, 0)
            await page.wait_for_timeout(600)
            assert await page.locator("#status").inner_text() == "Nenhuma fonte selecionada"
            assert not errors, errors
            await browser.close()
            print(
                "Navegador: tópicos, cores, esferas, marcadores, juntas, sete câmeras e painel responsivo OK."
            )
    finally:
        server.terminate()
        server.wait(timeout=5)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serve", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--real-model", action="store_true")
    parser.add_argument("--screenshot")
    options = parser.parse_args()
    if options.serve:
        serve()
    else:
        asyncio.run(check(options))
