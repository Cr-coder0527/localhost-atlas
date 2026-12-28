// Localhost Atlas for VS Code: a quick pick over `atlas --json`.
// No dependencies; requires the CLI: pip install localhost-atlas
const vscode = require('vscode');
const { execFile } = require('child_process');

function atlasCommand() {
  return vscode.workspace
    .getConfiguration('localhostAtlas')
    .get('command', 'atlas');
}

function fetchServices() {
  return new Promise((resolve, reject) => {
    execFile(atlasCommand(), ['--json'], { timeout: 15000 },
      (error, stdout, stderr) => {
        if (error) {
          reject(new Error(
            `Could not run "${atlasCommand()} --json". ` +
            'Install it with: pip install localhost-atlas' +
            (stderr ? `\n${stderr.trim()}` : '')));
          return;
        }
        try {
          resolve(JSON.parse(stdout));
        } catch (parseError) {
          reject(new Error(`Unexpected atlas output: ${parseError.message}`));
        }
      });
  });
}

function formatUptime(seconds) {
  if (seconds == null) return '-';
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m`;
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}h`;
  return `${Math.floor(seconds / 86400)}d`;
}

async function showPorts() {
  let services;
  try {
    services = await fetchServices();
  } catch (error) {
    vscode.window.showErrorMessage(error.message);
    return;
  }
  if (!services.length) {
    vscode.window.showInformationMessage(
      'Localhost Atlas: nothing listening. Your localhost is quiet.');
    return;
  }
  const items = services.map((svc) => ({
    label: `:${svc.port}  ${svc.custom_name || svc.process}`,
    description: [
      svc.project,
      svc.source,
      `up ${formatUptime(svc.uptime_seconds)}`,
      svc.zombie_suspect ? '⚠ zombie?' : '',
    ].filter(Boolean).join(' · '),
    detail: svc.detail || svc.guess || '',
    svc,
  }));
  const picked = await vscode.window.showQuickPick(items, {
    placeHolder: 'Listening ports — pick one to act on it',
    matchOnDescription: true,
  });
  if (!picked) return;
  const action = await vscode.window.showQuickPick(
    ['Copy port', 'Open in browser', 'Kill (in terminal)',
     'Restart (in terminal)'],
    { placeHolder: `Port ${picked.svc.port} (${picked.svc.process})` });
  if (!action) return;
  if (action === 'Copy port') {
    await vscode.env.clipboard.writeText(String(picked.svc.port));
    vscode.window.showInformationMessage(`Copied port ${picked.svc.port}`);
  } else if (action === 'Open in browser') {
    vscode.env.openExternal(
      vscode.Uri.parse(`http://127.0.0.1:${picked.svc.port}`));
  } else {
    const verb = action.startsWith('Kill') ? 'kill' : 'restart';
    const terminal = vscode.window.createTerminal('Localhost Atlas');
    terminal.show();
    // Confirmation happens in the terminal, same as the CLI.
    terminal.sendText(`${atlasCommand()} ${verb} ${picked.svc.port}`);
  }
}

let statusBar;

async function refreshStatusBar() {
  try {
    const services = await fetchServices();
    const zombies = services.filter((s) => s.zombie_suspect).length;
    statusBar.text = `$(radio-tower) ${services.length} ports` +
      (zombies ? ` $(warning) ${zombies}` : '');
    statusBar.tooltip = 'Localhost Atlas: show running ports';
  } catch {
    statusBar.text = '$(radio-tower) atlas';
    statusBar.tooltip =
      'Localhost Atlas: install with pip install localhost-atlas';
  }
  statusBar.show();
}

function activate(context) {
  statusBar = vscode.window.createStatusBarItem(
    vscode.StatusBarAlignment.Left, 90);
  statusBar.command = 'localhostAtlas.showPorts';
  context.subscriptions.push(
    statusBar,
    vscode.commands.registerCommand('localhostAtlas.showPorts', showPorts),
    vscode.commands.registerCommand('localhostAtlas.refresh',
      refreshStatusBar));
  refreshStatusBar();
}

function deactivate() {}

module.exports = { activate, deactivate };
