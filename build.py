# -*- coding: utf-8 -*-
import sys, importlib
from gen import Site
sys.path.insert(0, '.')
m = importlib.import_module('content')
Site(m.pack()).build_all()
