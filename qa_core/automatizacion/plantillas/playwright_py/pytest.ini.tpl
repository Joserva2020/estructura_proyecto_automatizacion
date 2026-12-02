[pytest]
pythonpath = .
testpaths = tests
# importlib: permite tests con el mismo nombre en carpetas distintas sin archivos __init__.py
addopts =
    --import-mode=importlib
    --browser chromium
    --screenshot only-on-failure
    --video retain-on-failure
    --tracing retain-on-failure
    --output test-results
    --html=reports/reporte.html
    --self-contained-html
