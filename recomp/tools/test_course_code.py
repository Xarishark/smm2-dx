#!/usr/bin/env python3
"""Test of the course code read for View Course on Wizul.us (Extras page), in the running game, through the autoplay driver (no desktop input, no focus:
see autoplay.py). It starts the game hidden, gets into a course (the one the game resumes in, or the Endless Challenge), and checks that the log names the
course's Course ID (mods/course_deaths.c) and that OpenCourse World knows a course by that ID. The game runs on a copy of the settings file. In an
Endless run it plays the player's own course, as the other tests do.

    python recomp/tools/test_course_code.py        (needs the game set up and signed in to OpenCourse World; takes about a minute)
"""
import json
import re
import shutil
import sys
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import autoplay  # noqa: E402

CONFIGS = [autoplay.DIST / 'smm2-dx_data' / 'ocw-config.json', autoplay.ROOT.parent / 'user' / 'ocw-config.json']  # (the launcher keeps it in user/)


class CourseCode(unittest.TestCase):
    def test_the_code_of_the_course_played_is_read(self):
        g = autoplay.Game()
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        ini = tmp / 'smm2.ini'  # (so the test never writes the player's own settings)
        src = autoplay.DIST / 'smm2-dx_data' / 'smm2.ini'
        ini.write_text(src.read_text() if src.exists() else '')
        g.launch(hidden=True, to_course_world=True, extra_env={'LARECOMP_SETTINGS': str(ini)})
        try:
            try:  # the game picks up where it was left: in a course
                g.wait(r'\[mod\] course playing: [1-9]', 25)
            except SystemExit:
                g.enter_endless()
            time.sleep(2)
            log = autoplay.LOG.read_text(errors='replace')  # (the code line comes just after the course's first line, which the waits above passed)
        finally:
            g.stop()
        codes = re.findall(r'\[mod\] course code: ([0-9A-Z]{3}-[0-9A-Z]{3}-[0-9A-Z]{3})\r?$', log, re.M)
        self.assertTrue(codes, 'the log names no course code')
        code = codes[-1]
        config = next((p for p in CONFIGS if p.exists()), None)
        if not config:
            self.skipTest('no ocw-config.json to ask OpenCourse World with (read: %s)' % code)
        cfg = json.loads(config.read_text())
        url = 'https://%s/api/courses/%s' % (cfg.get('domain') or cfg.get('host'), code)
        course = json.loads(urllib.request.urlopen(url, timeout=20).read())
        self.assertEqual(course['id'], code)


if __name__ == '__main__':
    unittest.main()
