# `docs`

For Aro's products only: it reaches aro.computer.

Sends aro.computer a `docs` dispatch, so its Sync docs workflow publishes the
product's guides and changelog within minutes. Use thearobot's `BOT_TOKEN`, from
the `Automations` environment.

```yaml
on:
  push:
    branches: [main]
    paths: ["docs/**", CHANGELOG.md]
jobs:
  publish:
    runs-on: ubuntu-latest
    environment:
      name: Automations
      deployment: false
    steps:
      - uses: arocomputer/actions/docs@<commit> # docs/v1.0.0
        with:
          token: ${{ secrets.BOT_TOKEN }}
```
