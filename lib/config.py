"""What a repository's .github/labels.json means, shared by labels, which creates the labels, and triage, which adds them.

An area or platform is labeled "area: NAME" or "platform: NAME" unless its entry
gives a "label" of its own; an area whose name has a prefix ("go: protocols") is
its own label. "rules" changes what triage adds without being told (RULES), and
"fields" what the issue forms call the area and platform questions.
"""

# The labels triage gives on its own, by rule name. labels.json can change any
# part of one, or turn it off with false.
RULES = {
    'ci': {'label': 'ci', 'paths': ['.github/workflows/**', '.github/actions/**', '.github/dependabot.yml']},
    'documentation': {'label': 'documentation', 'paths': ['docs/**', '**/*.md', 'LICENSE'], 'except': ['CHANGELOG.md']},
    'breaking': {'label': 'breaking'},
    'needs info': {'label': 'status: needs info'},
}


def areas(config):
    """Each area's label, as {name: label}."""
    return {name: area.get('label') or (name if ': ' in name else f'area: {name}')
            for name, area in config.get('areas', {}).items()}


def platforms(config):
    """Each platform's label, as {name: label}; platforms is a list of names, or {name: {"label": ...}}."""
    given = config.get('platforms', [])
    entries = given if isinstance(given, dict) else {name: {} for name in given}
    return {name: entry.get('label') or f'platform: {name}' for name, entry in entries.items()}


def rules(config):
    """Triage's rules with the repository's changes, without the ones it turned off."""
    given = config.get('rules', {})
    unknown = set(given) - set(RULES)
    if unknown:
        raise ValueError(f'rules are {", ".join(RULES)}, not {", ".join(sorted(unknown))}')
    return {name: {**rule, **given.get(name, {})} for name, rule in RULES.items() if given.get(name) is not False}


def fields(config):
    """The issue form questions that name an area and a platform, as (area, platform)."""
    given = config.get('fields', {})
    return given.get('area', 'Area'), given.get('platform', 'Platform')
