const allowed = [
  'PATH', 'HOME', 'CODEX_HOME', 'TMPDIR', 'TMP', 'TEMP',
  'LANG', 'LC_ALL', 'LC_CTYPE', 'TERM', 'NO_COLOR', 'COLUMNS', 'LINES',
];

export function agentEnvironment(source = process.env) {
  return Object.fromEntries(allowed.filter((name) => typeof source[name] === 'string')
    .map((name) => [name, source[name]]));
}
