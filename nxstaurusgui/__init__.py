#!/usr/bin/env python
#   This file is part of nexdatas - Tango Server for NeXus data writer
#
#    Copyright (C) 2014-2017 DESY, Jan Kotanski <jkotan@mail.desy.de>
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
#

""" --- NXS MacroGUI --
GUI for taurusgui
"""

from . import serverinfo
from . import config
from .release import __version__
from xml.dom import minidom
import logging
import tempfile


try:
    import tango
except Exception:
    import PyTango as tango


def replaceText(node, text):
    """
    replace text in the minidom node

    :param node: minidom node
    :type node: :class:`xml.dom.mindom.Node`
    :param text: new text
    :type text: new :obj:`str`
    """
    if node.firstChild.nodeType == node.TEXT_NODE:
        node.firstChild.replaceWholeText(text)


logger = logging.getLogger(__name__)


def splitTangoHost(name):
    """
    split the tango host from a device name

    :param name: device name or alias, e.g. tango://haso:10000/door/exp/01
    :type name: :obj:`str`
    :returns: tango host with its port or None, and the device name
    :rtype: (:obj:`str`, :obj:`str`)
    """
    name = str(name).strip()
    if name.lower().startswith("tango://"):
        name = name[8:]
    first, sep, rest = name.partition("/")
    if sep and ":" in first:
        return first, rest
    return None, name


def findMacroServer(db, door):
    """
    find the MacroServer of the door

    :param db: default tango database
    :type db: :class:`tango.Database`
    :param door: door name, also with its tango host or an alias
    :type door: :obj:`str`
    :returns: MacroServer device name, with the tango host if it is not
              the default one, or None
    :rtype: :obj:`str`
    """
    host, name = splitTangoHost(door)
    names = set([name.lower()])
    try:
        # the device name of an alias
        names.add(str(tango.DeviceProxy(door).name()).lower())
    except Exception:
        pass
    prefix = ""
    if host:
        hname, port = host.split(":", 1)
        if hname.split(".")[0].lower() != \
                str(db.get_db_host()).split(".")[0].lower() or \
                str(port) != str(db.get_db_port()):
            db = tango.Database(hname, int(port))
            prefix = "%s/" % host
    for dv in db.get_device_exported_for_class("MacroServer"):
        try:
            dp = tango.DeviceProxy(prefix + dv)
            dp.ping()
            doors = [splitTangoHost(dr)[1].lower()
                     for dr in (dp.DoorList or [])]
            if names.intersection(doors):
                return prefix + dv
        except Exception:
            pass


def findDevices():
    """
    find NXS and Sardana devices and store them in
    :class:`nxstaurusgui.serverinfo`
    """
    db = tango.Database()
    if not serverinfo.SELECTORSERVER_NAME:
        dvs = db.get_device_exported_for_class("NXSRecSelector")

        for dv in dvs:
            try:
                dp = tango.DeviceProxy(dv)
                dp.ping()
                if not serverinfo.DOOR_NAME:
                    serverinfo.DOOR_NAME = dp.Door
                serverinfo.SELECTORSERVER_NAME = dv
                break
            except Exception:
                pass
    elif not serverinfo.DOOR_NAME:
        try:
            dp = tango.DeviceProxy(serverinfo.SELECTORSERVER_NAME)
            dp.ping()
            serverinfo.DOOR_NAME = dp.Door
        except Exception:
            pass

    if not serverinfo.SELECTORSERVER_NAME:
        serverinfo.SELECTORSERVER_NAME = 'module'
    if not serverinfo.DOOR_NAME:
        dvs = db.get_device_exported_for_class("Door")

        for dv in dvs:
            try:
                dp = tango.DeviceProxy(dv)
                dp.ping()
                serverinfo.DOOR_NAME = dv
                break
            except Exception:
                pass

    if not serverinfo.MACROSERVER_NAME:
        if serverinfo.DOOR_NAME:
            try:
                serverinfo.MACROSERVER_NAME = findMacroServer(
                    db, serverinfo.DOOR_NAME)
            except Exception as e:
                # e.g. another tango host is not available
                logger.warning(str(e))
        if not serverinfo.MACROSERVER_NAME:
            logger.warning(
                "No running MacroServer of the door %s found: "
                "the macro panels will not work" % serverinfo.DOOR_NAME)


def changeXML(ifile):
    """
    replace device names from serverinfo in `ifile`

    :param ifile: file name
    :type ifile: :obj:`str`
    """
    with open(ifile, 'r') as content_file:
        xmlstring = content_file.read()
    indom = None
    findDevices()
    if serverinfo.SELECTORSERVER_NAME:
        if not indom:
            indom = minidom.parseString(xmlstring)
        modelnode = indom.getElementsByTagName("model")
        if modelnode:
            replaceText(modelnode[0], serverinfo.SELECTORSERVER_NAME)
    if serverinfo.DOOR_NAME:
        if not indom:
            indom = minidom.parseString(xmlstring)
        doornode = indom.getElementsByTagName("DOOR_NAME")
        if doornode:
            replaceText(doornode[0], serverinfo.DOOR_NAME)
    if serverinfo.MACROSERVER_NAME:
        if not indom:
            indom = minidom.parseString(xmlstring)
        macronode = indom.getElementsByTagName("MACROSERVER_NAME")
        if macronode:
            replaceText(macronode[0], serverinfo.MACROSERVER_NAME)
    try:
        __import__("nxsselector")
    except ImportError:
        try:
            __import__("nxselector")
            modulename = indom.getElementsByTagName("modulename")
            if modulename:
                replaceText(modulename[0], "nxselector.Selector")
        except ImportError:
            __import__("nxsselector")

    if indom:
        clxml = indom.toxml()
        if serverinfo.TMPFILE:
            f = open(serverinfo.TMPFILE, 'wb')
        else:
            f = tempfile.NamedTemporaryFile(delete=False)
        if hasattr(clxml, "encode"):
            clxml = clxml.encode('utf-8')
        f.write(clxml)
        f.close()
        serverinfo.TMPFILE = f.name
        return f.name


if serverinfo.FIND:
    newfile = changeXML('%s/data/config.xml' % __path__[0])
    if newfile:
        config.XML_CONFIG = newfile

XML_CONFIG_DIR, XML_CONFIG = config.XML_CONFIG_DIR, config.XML_CONFIG

__all__ = ['XML_CONFIG_DIR', 'XML_CONFIG', '__version__']
