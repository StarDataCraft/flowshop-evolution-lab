from setuptools import setup, Extension
# optional=True: without a C compiler the package still installs and uses the pure-Python engine.
setup(ext_modules=[Extension("flowshop_solver._core", ["src/flowshop_solver/_core.c"], extra_compile_args=["-O3"], optional=True)])
