/**
 * Cloudflare Worker — Profit+ YouTube Niche Analyzer Bot
 *
 * Environment variables (set in Cloudflare dashboard):
 *   TELEGRAM_BOT_TOKEN  — from BotFather
 *   GITHUB_PAT          — Personal Access Token with repo:write scope
 *   GITHUB_REPO         — "username/repo-name"
 *
 * KV namespace:
 *   USER_EMAILS         — bind as USER_EMAILS in Cloudflare dashboard
 *                         stores: telegram_user_id → email address
 */

const HELP_TEXT = `
*Profit+ YouTube Niche Analyzer* 📊

Commands:
/register your@email.com — Save your email address
/analyze <niche> — Generate a YouTube niche report (e.g. /analyze AI tools)
/myemail — Show your registered email
/help — Show this message

Example:
  /register john@example.com
  /analyze personal finance
`.trim();

export default {
  async fetch(request, env) {
    if (request.method !== "POST") {
      return new Response("OK", { status: 200 });
    }

    let update;
    try {
      update = await request.json();
    } catch {
      return new Response("Bad Request", { status: 400 });
    }

    const message = update?.message;
    if (!message || !message.text) {
      return new Response("OK", { status: 200 });
    }

    const chatId = String(message.chat.id);
    const userId = String(message.from.id);
    const text = message.text.trim();

    if (text.startsWith("/register")) {
      return handleRegister(text, userId, chatId, env);
    } else if (text.startsWith("/analyze")) {
      return handleAnalyze(text, userId, chatId, env);
    } else if (text.startsWith("/myemail")) {
      return handleMyEmail(userId, chatId, env);
    } else if (text.startsWith("/start") || text.startsWith("/help")) {
      return sendMessage(chatId, HELP_TEXT, env, "Markdown");
    } else {
      return sendMessage(
        chatId,
        "Unknown command. Send /help for usage instructions.",
        env
      );
    }
  },
};

// ── Command handlers ─────────────────────────────────────────────────────────

async function handleRegister(text, userId, chatId, env) {
  const parts = text.split(/\s+/);
  const email = parts[1];

  if (!email || !isValidEmail(email)) {
    return sendMessage(
      chatId,
      "❌ Please provide a valid email address.\nExample: /register your@email.com",
      env
    );
  }

  await env.USER_EMAILS.put(userId, email);
  return sendMessage(
    chatId,
    `✅ Email registered: *${email}*\n\nYou can now run /analyze <niche> to generate reports.`,
    env,
    "Markdown"
  );
}

async function handleMyEmail(userId, chatId, env) {
  const email = await env.USER_EMAILS.get(userId);
  if (!email) {
    return sendMessage(
      chatId,
      "No email registered yet. Use /register your@email.com to set one.",
      env
    );
  }
  return sendMessage(chatId, `📧 Your registered email: *${email}*`, env, "Markdown");
}

async function handleAnalyze(text, userId, chatId, env) {
  // Extract niche: everything after /analyze
  const niche = text.replace(/^\/analyze\s*/i, "").trim();

  if (!niche) {
    return sendMessage(
      chatId,
      "❌ Please specify a niche.\nExample: /analyze AI tools",
      env
    );
  }

  if (niche.length > 100) {
    return sendMessage(chatId, "❌ Niche is too long. Please keep it under 100 characters.", env);
  }

  const email = await env.USER_EMAILS.get(userId);
  if (!email) {
    return sendMessage(
      chatId,
      "❌ No email registered.\nPlease register first with:\n/register your@email.com",
      env
    );
  }

  // Trigger GitHub Actions
  const triggered = await triggerGitHubAction(niche, email, chatId, env);
  if (!triggered) {
    return sendMessage(
      chatId,
      "❌ Failed to start the analysis pipeline. Please try again in a few minutes.",
      env
    );
  }

  return sendMessage(
    chatId,
    `🚀 Generating your Profit+ report for *${niche}*\n\n📧 Report will be sent to: ${email}\n⏱ Estimated time: 5–10 minutes\n\nI'll send you updates as each step completes.`,
    env,
    "Markdown"
  );
}

// ── GitHub Actions trigger ───────────────────────────────────────────────────

async function triggerGitHubAction(niche, recipientEmail, chatId, env) {
  const [owner, repo] = env.GITHUB_REPO.split("/");
  const url = `https://api.github.com/repos/${owner}/${repo}/dispatches`;

  const response = await fetch(url, {
    method: "POST",
    headers: {
      Authorization: `token ${env.GITHUB_PAT}`,
      Accept: "application/vnd.github.v3+json",
      "Content-Type": "application/json",
      "User-Agent": "ProfitPlus-Bot/1.0",
    },
    body: JSON.stringify({
      event_type: "analyze_niche",
      client_payload: {
        niche: niche,
        recipient_email: recipientEmail,
        chat_id: chatId,
      },
    }),
  });

  return response.status === 204;
}

// ── Telegram API helper ──────────────────────────────────────────────────────

async function sendMessage(chatId, text, env, parseMode = null) {
  const body = { chat_id: chatId, text };
  if (parseMode) body.parse_mode = parseMode;

  await fetch(
    `https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }
  );

  return new Response("OK", { status: 200 });
}

// ── Utils ────────────────────────────────────────────────────────────────────

function isValidEmail(email) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}
