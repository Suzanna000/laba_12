// Минимальное расширение VS Code: выделение → OpenAI → Webview-панель.
// Установка: в VS Code «Extensions: Install from Location…» → папка vscode-extension.

const vscode = require("vscode");
const https = require("https");

/**
 * @param {string} apiKey
 * @param {string} model
 * @param {string} userContent
 * @returns {Promise<string>}
 */
function callOpenAI(apiKey, model, userContent) {
  const body = JSON.stringify({
    model,
    temperature: 0.2,
    max_tokens: 1500,
    messages: [
      {
        role: "system",
        content:
          "Ты — senior-разработчик. Объясняй код кратко и по делу на русском. Отмечай риски и краевые случаи.",
      },
      { role: "user", content: userContent },
    ],
  });
  return new Promise((resolve, reject) => {
    const req = https.request(
      "https://api.openai.com/v1/chat/completions",
      {
        method: "POST",
        headers: {
          Authorization: `Bearer ${apiKey}`,
          "Content-Type": "application/json",
          "Content-Length": Buffer.byteLength(body),
        },
      },
      (res) => {
        let data = "";
        res.on("data", (c) => (data += c));
        res.on("end", () => {
          if (res.statusCode && res.statusCode >= 400) {
            reject(new Error(`OpenAI HTTP ${res.statusCode}: ${data}`));
            return;
          }
          try {
            const j = JSON.parse(data);
            const text = j.choices?.[0]?.message?.content?.trim() || "(пустой ответ)";
            resolve(text);
          } catch (e) {
            reject(e);
          }
        });
      }
    );
    req.on("error", reject);
    req.write(body);
    req.end();
  });
}

/**
 * @param {vscode.ExtensionContext} context
 */
function activate(context) {
  const disposable = vscode.commands.registerCommand("restaurantLab.explainSelection", async () => {
    const editor = vscode.window.activeTextEditor;
    if (!editor) {
      vscode.window.showWarningMessage("Нет активного редактора");
      return;
    }
    const text = editor.document.getText(editor.selection);
    if (!text.trim()) {
      vscode.window.showWarningMessage("Выделите фрагмент кода");
      return;
    }
    const cfg = vscode.workspace.getConfiguration("restaurantLab");
    const apiKey = cfg.get("openaiApiKey") || "";
    const model = cfg.get("openaiModel") || "gpt-4o-mini";
    const custom = (cfg.get("customPrompt") || "").trim();
    const prompt =
      custom ||
      "Объясни этот фрагмент кода простым языком: что делает, какие зависимости, возможные ошибки.\n\n```\n" +
      text +
      "\n```";

    if (!apiKey) {
      vscode.window.showErrorMessage(
        "Задайте restaurantLab.openaiApiKey в настройках (JSON: Preferences: Open User Settings)"
      );
      return;
    }

    const panel = vscode.window.createWebviewPanel(
      "restaurantLabExplain",
      "Объяснение ИИ",
      vscode.ViewColumn.Beside,
      { enableScripts: false }
    );
    panel.webview.html =
      "<html><body><p>Запрос к модели…</p><pre style='white-space:pre-wrap;font-family:system-ui'></pre></body></html>";

    try {
      const answer = await callOpenAI(apiKey, model, prompt);
      const esc = answer.replace(/&/g, "&amp;").replace(/</g, "&lt;");
      panel.webview.html = `<html><body><h2>Ответ</h2><pre style="white-space:pre-wrap;font-family:system-ui">${esc}</pre></body></html>`;
    } catch (e) {
      panel.webview.html = `<html><body><p style="color:#a00">Ошибка: ${String(
        e && e.message ? e.message : e
      )}</p></body></html>`;
    }
  });
  context.subscriptions.push(disposable);
}

function deactivate() {}

module.exports = { activate, deactivate };
