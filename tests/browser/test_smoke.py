"""Exercise the demo through its public command and browser controls."""
from __future__ import annotations

import os
import signal
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]


class DemoSmokeTests(unittest.TestCase):
    def setUp(self):
        profile = tempfile.TemporaryDirectory()
        self.addCleanup(profile.cleanup)
        self.profile = Path(profile.name)
        server = subprocess.Popen(
            [sys.executable, "-u", "desk.py", "--demo", "--no-browser", "--host", "127.0.0.1", "--port", "0"],
            cwd=ROOT, env={**os.environ, "OWNERS_DESK_HOME": profile.name},
            stdout=subprocess.PIPE, text=True,
        )
        self.addCleanup(self.stop_server, server)
        self.url = server.stdout.readline().strip().split()[-1]
        self.assertTrue(self.url.startswith("http://127.0.0.1:"))
        self.pw = sync_playwright().start()
        self.addCleanup(self.pw.stop)

    @staticmethod
    def stop_server(server):
        if server.poll() is None:
            if os.name == "nt":
                server.terminate()
            else:
                server.send_signal(signal.SIGINT)
            server.wait(timeout=10)
        server.stdout.close()

    def open_desk(self, mobile=False, configure=None):
        engine = self.pw.webkit if mobile else self.pw.chromium
        browser = engine.launch(headless=True)
        self.addCleanup(browser.close)
        width, height = (390, 844) if mobile else (1280, 800)
        page = browser.new_page(viewport={"width": width, "height": height}, is_mobile=mobile, has_touch=mobile)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        self.addCleanup(self.assertEqual, errors, [])
        if configure:
            configure(page)
        page.goto(self.url)
        expect(page).to_have_title("Owner's Desk · Demo")
        return page

    def capture(self, page, name):
        path = os.environ.get("DESK_SMOKE_PICTURES")
        if path:
            Path(path).mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(Path(path) / (name + ".png")))

    def check_width(self, page):
        for frame in page.frames:
            self.assertTrue(frame.evaluate("document.documentElement.scrollWidth <= innerWidth"),
                            frame.url)

    def test_desktop_review_and_edit(self):
        page = self.open_desk()
        inbox = page.frame_locator('iframe[title="Agent Inbox"]')
        notes = page.frame_locator('iframe[title="Notes"]')
        expect(inbox.get_by_role("heading", name="Approve the hill print")).to_be_visible()
        expect(notes.locator("#note-title")).to_have_value("East wall plan")
        left = page.locator('.win[data-slug="inbox"]').bounding_box()
        right = page.locator('.win[data-slug="notes"]').bounding_box()
        self.assertLessEqual(left["x"] + left["width"], right["x"])
        self.assertLessEqual(right["x"] + right["width"], 1280)
        self.check_width(page)
        self.capture(page, "desktop")
        inbox.get_by_role("button", name="Approve", exact=True).click()
        expect(inbox.locator("#sb-counts")).to_have_text("1 open · 2 completed")
        notes.locator("#note-body").fill("Use the east wall for the second row.")
        notes.get_by_role("button", name="Save Note").click()
        expect(notes.locator("#sb-status")).to_have_text("Saved locally")
        page.reload()
        expect(notes.locator("#note-body")).to_have_value("Use the east wall for the second row.")
        expect(inbox.locator("#sb-counts")).to_have_text("1 open · 2 completed")
        self.assertEqual(list(self.profile.iterdir()), [])

    def test_phone_review_and_open_notes(self):
        page = self.open_desk(mobile=True)
        inbox = page.frame_locator('iframe[title="Agent Inbox"]')
        approve = inbox.get_by_role("button", name="Approve", exact=True)
        expect(approve).to_be_in_viewport()
        self.assertGreaterEqual(approve.bounding_box()["height"], 44)
        self.assertEqual(page.locator(".win").count(), 1)
        self.check_width(page)
        self.capture(page, "phone")
        approve.tap()
        expect(inbox.get_by_role("button", name="Reopen")).to_be_visible()
        close = page.get_by_role("button", name="Close", exact=True)
        for side in ("width", "height"):
            self.assertGreaterEqual(close.bounding_box()[side], 44)
        inbox.get_by_role("button", name="Open Notes").tap()
        notes = page.frame_locator('iframe[title="Notes"]')
        expect(notes.locator("#note-title")).to_have_value("East wall plan")
        expect(page.locator("#tasks .task-btn:not(.active) svg")).to_be_visible()
        notes.get_by_role("button", name="Packing list").tap()
        expect(notes.locator("#note-body")).to_have_value("6 oak frames\n6 paper labels\n1 roll of hanging tape")
        self.check_width(page)
        self.capture(page, "phone-notes")

    def test_open_a_tool_with_one_click(self):
        page = self.open_desk()
        icon = page.locator('#desktop button[data-slug="welcome"]')
        icon.click()
        frame = page.frame_locator('iframe[title="Welcome & Tribute"]')
        expect(frame.get_by_role("heading", name="Welcome to Owner's Desk")).to_be_visible()
        frame.get_by_role("button", name="Open Agent Inbox").click()
        expect(page.locator('.win.front[data-slug="inbox"]')).to_be_visible()
        self.check_width(page)

    def test_demo_empty_windows(self):
        def empty_counts(route):
            response = route.fetch()
            data = response.json()
            data.update(inbox_open=0, inbox_total=0)
            route.fulfill(response=response, json=data)

        def empty_windows(page):
            page.route("**/api/bootstrap", empty_counts)
            page.route("**/api/inbox", lambda route: route.fulfill(json={"items": [], "open_count": 0}))
            page.route("**/api/notes", lambda route: route.fulfill(json={"notes": []}))

        for mobile, name in ((False, "desktop"), (True, "phone")):
            with self.subTest(view=name):
                page = self.open_desk(mobile=mobile, configure=empty_windows)
                inbox = page.frame_locator('iframe[title="Agent Inbox"]')
                expect(inbox.get_by_role("heading", name="All clear")).to_be_visible()
                expect(page.locator("#tray-inbox-badge")).to_be_hidden()
                if not mobile:
                    notes = page.frame_locator('iframe[title="Notes"]')
                    expect(notes.locator("#sb-count")).to_have_text("0 notes")
                self.check_width(page)
                self.capture(page, name + "-empty")

    def test_names_and_card_text_render_as_text(self):
        label = '<b>Hill & field</b> "proof"'

        def sample_manifest(route):
            response = route.fetch()
            data = response.json()
            piece = next(p for p in data["pieces"] if p["slug"] == "notes")
            piece.update(name=label, summary=label)
            route.fulfill(response=response, json=data)

        def sample_card(page):
            page.route("**/api/bootstrap", sample_manifest)
            response = page.request.post(self.url + "/api/inbox", data={"title": label, "summary": label})
            self.assertEqual(response.status, 201)

        page = self.open_desk(configure=sample_card)
        for selector in ('#desktop [data-slug="notes"]', '.win[data-slug="notes"] .win-title', "#sm-pinned"):
            expect(page.locator(selector)).to_contain_text(label)
            expect(page.locator(selector + " b")).to_have_count(0)
        inbox = page.frame_locator('iframe[title="Agent Inbox"]')
        expect(inbox.get_by_role("heading", name=label, exact=True)).to_be_visible()
        expect(inbox.locator("#detail-pane b")).to_have_count(0)
