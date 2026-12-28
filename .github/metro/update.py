"""Refresh the six Commit Metro graphics with GitHub's built-in workflow token."""
from collections import Counter
from datetime import date, datetime, timezone
import json
import os
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

from draw import metro_map, stack, timetable, themes

ROOT = Path(__file__).resolve().parents[2]
OWNER = os.environ['GITHUB_REPOSITORY_OWNER']
REPOS = """
query($login:String!, $cursor:String) {
  user(login:$login) {
    createdAt
    repositories(first:100, after:$cursor, ownerAffiliations:OWNER, privacy:PUBLIC,
                 orderBy:{field:CREATED_AT, direction:DESC}) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes {
        name isPrivate stargazerCount primaryLanguage { name color }
        languages(first:100,orderBy:{field:SIZE,direction:DESC}) {
          totalSize
          edges { size node { name color } }
        }
      }
    }
  }
}
"""
CALENDAR = """
query($login:String!, $start:DateTime!, $end:DateTime!) {
  user(login:$login) {
    contributionsCollection(from:$start,to:$end) {
      contributionCalendar {
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
}
"""


def github(query, **variables):
    data = json.dumps(dict(query=query, variables=dict(login=OWNER, **variables))).encode()
    req = Request('https://api.github.com/graphql', data, {
        'Authorization': 'Bearer ' + os.environ['GH_TOKEN'],
        'Content-Type': 'application/json',
        'User-Agent': 'commit-metro-profile',
    })
    for attempt in range(3):
        try:
            with urlopen(req, timeout=30) as response:
                result = json.load(response)
            if result.get('errors'):
                raise RuntimeError([e['message'] for e in result['errors']])
            return result['data']['user']
        except (URLError, TimeoutError) as exc:
            if attempt == 2 or (isinstance(exc, HTTPError) and exc.code < 500):
                raise
            time.sleep(2 ** (attempt + 1))


def projects():
    cursor, repos = None, {}
    while True:
        user = github(REPOS, cursor=cursor)
        page = user['repositories']
        for repo in page['nodes']:
            if repo['isPrivate'] is not False:
                raise ValueError('Unexpected repository visibility')
            repos[repo['name']] = repo
        if not page['pageInfo']['hasNextPage']:
            break
        cursor = page['pageInfo']['endCursor']
    if len(repos) != page['totalCount']:
        raise ValueError('Incomplete repository list. Keeping the previous graphics.')
    # Avoid counting the profile generator itself as a project or programming language.
    return [r for r in repos.values() if r['name'].lower() != OWNER.lower()], int(user['createdAt'][:4])


def activity(first_year, now):
    days = {}
    for year in range(first_year, now.year + 1):
        end = now.strftime('%Y-%m-%dT%H:%M:%SZ') if year == now.year else f'{year}-12-31T23:59:59Z'
        user = github(CALENDAR, start=f'{year}-01-01T00:00:00Z', end=end)
        weeks = user['contributionsCollection']['contributionCalendar']['weeks']
        for week in weeks:
            for day in week['contributionDays']:
                when = date.fromisoformat(day['date'])
                if when.year == year and when <= now.date():
                    days[when] = day['contributionCount'], day['contributionLevel']
    if now.date() not in days:
        raise ValueError('Incomplete contribution calendar')
    return days


def summarize(repos):
    groups, colors, sizes = {}, {}, Counter()
    for repo in repos:
        primary = repo['primaryLanguage'] or {'name': 'Other', 'color': '#758597'}
        groups.setdefault(primary['name'], []).append(repo['name'])
        colors[primary['name']] = primary['color']
        languages = repo['languages']
        for edge in languages['edges']:
            name = edge['node']['name']
            colors[name] = edge['node']['color']
            sizes[name] += edge['size']
        # Account for the long tail even when a project uses more than 100 languages.
        remainder = languages['totalSize'] - sum(e['size'] for e in languages['edges'])
        if remainder > 0:
            sizes['Other'] += remainder
    return groups, colors, sizes


def main():
    repos, year = projects()
    now = datetime.now(timezone.utc)
    days = activity(year, now)
    groups, colors, sizes = summarize(repos)
    stars = sum(r['stargazerCount'] for r in repos)
    about = ET.parse(ROOT / 'assets/about-dark.svg')
    avatar = about.find('.//{http://www.w3.org/2000/svg}image').get('href')
    if not avatar.startswith('data:image/png;base64,'):
        raise ValueError('Expected the inline profile image')
    images = {}
    for mode, theme in themes.items():
        images[f'map-{mode}'] = metro_map(theme, OWNER, avatar, groups, colors)
        images[f'stack-{mode}'] = stack(theme, sizes, colors, len(repos), stars)
        images[f'log-{mode}'] = timetable(theme, days, now.date())
    for name, data in images.items():
        root = ET.fromstring(data)
        if name.startswith('map-'):
            stops = [node.get('data-repo') for node in root.iter() if 'data-repo' in node.attrib]
            if sorted(stops) != sorted(r['name'] for r in repos):
                raise ValueError('Every project must have exactly one station')
    target = ROOT / 'assets/metro'
    target.mkdir(parents=True, exist_ok=True)
    for name, data in images.items():
        (target / f'{name}.svg').write_text(data, encoding='utf-8')
    print(f'Built both themes for {len(repos)} public projects on {len(groups)} lines.')


if __name__ == '__main__':
    main()
