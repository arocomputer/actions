# `docs`

`docs` is for Aro products only. It sends aro.computer a `docs` dispatch so
the site's Sync docs workflow publishes the product's guides and changelog
within minutes. The dispatch carries the repository's name as
`client_payload.product`, so the site syncs that product and no other.

Use thearobot's `BOT_TOKEN` from the `Automations` environment.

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
