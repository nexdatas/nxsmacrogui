#!/usr/bin/env python
#   This file is part of nexdatas - Tango Server for NeXus data writer
#
#    Copyright (C) 2012-2018 DESY, Jan Kotanski <jkotan@mail.desy.de>
#
#    nexdatas is free software: you can redistribute it and/or modify
#    it under the terms of the GNU General Public License as published by
#    the Free Software Foundation, either version 3 of the License, or
#    (at your option) any later version.
#
#    nexdatas is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU General Public License for more details.
#
#    You should have received a copy of the GNU General Public License
#    along with nexdatas.  If not, see <http://www.gnu.org/licenses/>.
# \package test nexdatas
# \file XMLConfiguratorTest.py
# unittests for field Tags running Tango Server
#
import unittest
from unittest.mock import MagicMock, patch
import os
import sys
import random
import struct
import binascii
import nxsselector
import nxstaurusgui
from nxstaurusgui import NXSMacroGUI, heartbeat, release, serverinfo

import taurus.qt.qtgui.application

try:
    from cStringIO import StringIO
except ImportError:
    from io import StringIO


# if 64-bit machione
IS64BIT = (struct.calcsize("P") == 8)

# from nxsconfigserver.XMLConfigurator  import XMLConfigurator
# from nxsconfigserver.Merger import Merger
# from nxsconfigserver.Errors import (
# NonregisteredDBRecordError, UndefinedTagError,
#                                    IncompatibleNodeError)
# import nxsconfigserver


def myinput(w, text):
    myio = os.fdopen(w, 'w')
    myio.write(text)

    # myio.close()


# test fixture
class NXSMacroGUITest(unittest.TestCase):

    # constructor
    # \param methodName name of the test method
    def __init__(self, methodName):
        unittest.TestCase.__init__(self, methodName)

        self.helperror = "Error: too few arguments\n"

        self.helpinfo = """[-h] [-s SERVER] """ \
            """[-d DOOR] [--log LOG]

NeXus Macro GUI

optional arguments:
  -h, --help            show this help message and exit
  -s SERVER, --server SERVER
                        selector server
  -d DOOR, --door DOOR  door device name
  --log LOG             logging level, i.e. debug, info, warning, """ \
      """error, critical
"""
        self.helpinfo2 = """[-h] [-s SERVER] """ \
            """[-d DOOR] [--log LOG]

NeXus Macro GUI

options:
  -h, --help           show this help message and exit
  -s, --server SERVER  selector server
  -d, --door DOOR      door device name
  --log LOG            logging level, i.e. debug, info, warning, """ \
      """error, critical
"""
        try:
            # random seed
            self.seed = int(binascii.hexlify(os.urandom(16)), 16)
        except NotImplementedError:
            import time
            # random seed
            self.seed = int(time.time() * 256)  # use fractional seconds

        self.__rnd = random.Random(self.seed)

        self._bint = "int64" if IS64BIT else "int32"
        self._buint = "uint64" if IS64BIT else "uint32"
        self._bfloat = "float64" if IS64BIT else "float32"

        self.__args = '{"db":"nxsconfig", ' \
                      '"read_default_file":"/etc/my.cnf", "use_unicode":true}'
        self.__cmps = []
        self.__ds = []
        self.__man = []
        self.children = ("record", "doc", "device", "database", "query",
                         "datasource", "result")

        from os.path import expanduser
        home = expanduser("~")
        self.__args2 = '{"db":"nxsconfig", ' \
                       '"read_default_file":"%s/.my.cnf", ' \
                       '"use_unicode":true}' % home

    # test starter
    # \brief Common set up
    def setUp(self):
        print("\nsetting up...")
        print("SEED = %s" % self.seed)

    # test closer
    # \brief Common tear down
    def tearDown(self):
        print("tearing down ...")

    # Exception tester
    # \param exception expected exception
    # \param method called method
    # \param args list with method arguments
    # \param kwargs dictionary with method arguments
    def myAssertRaise(self, exception, method, *args, **kwargs):
        try:
            error = False
            method(*args, **kwargs)
        except Exception:
            error = True
        self.assertEqual(error, True)

    # comp_available test
    # \brief It tests Nxsmacrogui
    def mtest_default(self):
        fun = sys._getframe().f_code.co_name
        print("Run: %s.%s() " % (self.__class__.__name__, fun))

        old_stdout = sys.stdout
        old_stderr = sys.stderr
        sys.stdout = mystdout = StringIO()
        sys.stderr = mystderr = StringIO()
        old_argv = sys.argv
        sys.argv = ['nxsmacrogui']
        try:
            with self.assertRaises(SystemExit):
                NXSMacroGUI.main()
        except Exception:
            NXSMacroGUI.main()

        sys.argv = old_argv
        sys.stdout = old_stdout
        sys.stderr = old_stderr
        vl = mystdout.getvalue()
        er = mystderr.getvalue()
        print(vl)
        print(er)
        # self.assertEqual(self.helpinfo, vl)
        # self.assertEqual(self.helperror, er)

    # comp_available test
    # \brief It tests Nxsmacrogui
    def test_version(self):
        fun = sys._getframe().f_code.co_name
        print("Run: %s.%s() " % (self.__class__.__name__, fun))

        ver = nxsselector.__version__
        self.assertTrue(ver)
        self.assertTrue("." in ver)

    # comp_available tesQt
    # \brief It tests XMLConfigurator
    def test_help(self):
        fun = sys._getframe().f_code.co_name
        print("Run: %s.%s() " % (self.__class__.__name__, fun))

        helps = ['--help', '-h']
        Application = taurus.qt.qtgui.application.TaurusApplication
        for hl in helps:
            old_stdout = sys.stdout
            old_stderr = sys.stderr
            sys.stdout = mystdout = StringIO()
            sys.stderr = mystderr = StringIO()
            old_argv = sys.argv
            sys.argv = ['nxsmacrogui', hl]
            if Application.instance() is None:
                with self.assertRaises(SystemExit):
                    NXSMacroGUI.main()
            sys.argv = old_argv
            sys.stdout = old_stdout
            sys.stderr = old_stderr
            vl = mystdout.getvalue()
            er = mystderr.getvalue()
            # print(vl)
            # print(er)
            if Application.instance() is None:
                vt = "".join(vl.split()).replace(
                    "optionalarguments:", "options:")
                if sys.version_info >= (3, 13):
                    helpinfo = "".join(self.helpinfo2.split()).replace(
                        "optionalarguments:", "options:")
                    self.assertTrue(
                        vt.endswith(helpinfo))
                else:
                    helpinfo = "".join(self.helpinfo.split()).replace(
                        "optionalarguments:", "options:")
                    self.assertTrue(
                        vt.endswith(helpinfo))
                self.assertEqual('', er)


class NXSTaurusGUIDevicesTest(unittest.TestCase):
    """ arguments and devices, without a tango database and a GUI """

    def setUp(self):
        for name in ("DOOR_NAME", "MACROSERVER_NAME", "FIND", "TMPFILE",
                     "SELECTORSERVER_NAME"):
            patcher = patch.object(serverinfo, name, None)
            patcher.start()
            self.addCleanup(patcher.stop)

    def main(self, *args):
        """ arguments of taurus """
        argv = []
        with patch("taurus.qt.qtgui.taurusgui.taurusgui.main", create=True,
                   side_effect=lambda: argv.extend(sys.argv)), \
                patch.object(NXSMacroGUI, "setLoggerLevel") as level, \
                patch.object(sys, "argv", ["nxsmacrogui"] + list(args)):
            NXSMacroGUI.main()
        return argv, level

    def test_arguments(self):
        confdir = os.path.dirname(NXSMacroGUI.__file__)
        for args in (["--log", "debug"], ["--log=debug"],
                     ["--door", "door/exp/01"], ["--door=door/exp/01"],
                     ["-d", "door/exp/01"], ["-ddoor/exp/01"],
                     ["--ser", "nxs/sel/1", "--log", "debug"],
                     ["-s", "nxs/sel/1", "-d", "door/exp/01",
                      "--log", "debug"], []):
            with self.subTest(args=args):
                serverinfo.DOOR_NAME = None
                serverinfo.SELECTORSERVER_NAME = None
                argv, level = self.main(*args)
                self.assertEqual(argv, ["nxsmacrogui", confdir])
                text = " ".join(args)
                self.assertEqual(level.called, "debug" in text)
                self.assertEqual(
                    serverinfo.DOOR_NAME,
                    "door/exp/01" if "door/exp" in text else None)
                self.assertEqual(
                    serverinfo.SELECTORSERVER_NAME,
                    "nxs/sel/1" if "nxs/sel" in text else None)

    def test_without_x11_attribute(self):
        from taurus.external.qt import Qt
        with patch.object(Qt.QCoreApplication, "setAttribute",
                          side_effect=AttributeError("AA_X11InitThreads")):
            self.assertEqual(len(self.main()[0]), 2)

    def tango(self):
        """ tango module with MacroServers of two tango hosts """
        doors = {
            "ms/exp/01": ["door/exp/00", "Door/exp/01"],
            "ms/exp/02": ["tango://haso:10000/door/exp/02"],
            "other:10000/ms/exp/01": ["door/exp/07"]}
        aliases = {"mydoor": "door/exp/01"}

        def proxy(name):
            dp = MagicMock()
            dp.name.return_value = aliases.get(name, name)
            dp.DoorList = doors.get(name)
            return dp

        def database(host="haso", port=10000):
            db = MagicMock()
            db.get_db_host.return_value = host + ".desy.de"
            db.get_db_port.return_value = str(port)
            db.get_device_exported_for_class.side_effect = \
                lambda cls: [
                    "ms/exp/01", "ms/exp/02"] if cls == "MacroServer" else []
            return db
        module = MagicMock()
        module.DeviceProxy.side_effect = proxy
        module.Database.side_effect = database
        return patch.object(nxstaurusgui, "tango", module)

    def test_macroserver(self):
        with self.tango():
            for door, macroserver in (
                    ("door/exp/01", "ms/exp/01"),
                    ("DOOR/EXP/01", "ms/exp/01"),
                    ("mydoor", "ms/exp/01"),
                    ("haso:10000/door/exp/01", "ms/exp/01"),
                    ("tango://haso.desy.de:10000/door/exp/02", "ms/exp/02"),
                    ("other:10000/door/exp/07", "other:10000/ms/exp/01"),
                    # a door of another tango host
                    ("other:10000/door/exp/01", None),
                    ("door/exp/09", None)):
                with self.subTest(door=door):
                    serverinfo.DOOR_NAME = door
                    serverinfo.MACROSERVER_NAME = None
                    with patch.object(nxstaurusgui.logger,
                                      "warning") as warning:
                        nxstaurusgui.findDevices()
                    self.assertEqual(
                        serverinfo.MACROSERVER_NAME, macroserver)
                    self.assertEqual(warning.called, macroserver is None)

    def test_change_twice(self):
        # the temporary file written again
        config = os.path.join(os.path.dirname(nxstaurusgui.__file__),
                              "data", "config.xml")
        with self.tango():
            serverinfo.DOOR_NAME = "door/exp/01"
            fname = nxstaurusgui.changeXML(config)
            self.addCleanup(os.remove, fname)
            with open(fname) as fl:
                first = fl.read()
            self.assertIn("ms/exp/01", first)
            self.assertEqual(nxstaurusgui.changeXML(config), fname)
            with open(fname) as fl:
                self.assertEqual(fl.read(), first)

    def test_heartbeat_model(self):
        # the widget without its constructor
        widget = MagicMock(_attr="position")
        with patch.object(heartbeat.TaurusValue, "setModel") as base:
            for model, expected in (("p09/motor/1", "p09/motor/1/position"),
                                    ("", ""), (None, None)):
                heartbeat.TaurusValueHB.setModel(widget, model)
                base.assert_called_with(widget, expected)
            heartbeat.TaurusValueHB.setModel(widget, None, key="k")
            base.assert_called_with(widget, None, key="k")

    def test_package_version(self):
        self.assertEqual(nxstaurusgui.__version__, release.__version__)


if __name__ == '__main__':
    unittest.main()
