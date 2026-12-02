name: Pruebas E2E

on:
  push:
    branches: [main]
  pull_request:
  workflow_dispatch:

jobs:
  e2e:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
          cache: pip
      - run: pip install -r requirements.txt
      - run: playwright install --with-deps chromium
      - run: pytest
        env:
          # Define estos valores en Settings > Secrets and variables > Actions
          BASE_URL: ${{ secrets.BASE_URL }}
{{VARIABLES_CI}}
      - uses: actions/upload-artifact@v4
        if: always()
        with:
          name: reporte-pruebas
          path: |
            reports/
            test-results/
          retention-days: 14
