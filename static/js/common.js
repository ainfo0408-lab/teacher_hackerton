// 공통 유틸
async function api(url, options = {}) {
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = new Error(data.error || `요청 실패 (${res.status})`);
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

async function logout() {
  await fetch('/api/logout', { method: 'POST' });
  location.href = '/login';
}

function typesetMath(el) {
  if (window.MathJax && MathJax.typesetPromise) {
    return MathJax.typesetPromise(el ? [el] : undefined).catch(() => {});
  }
  return Promise.resolve();
}

function escapeHtml(s) {
  return String(s ?? '')
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

const OPTION_LABELS = ['①', '②', '③', '④', '⑤'];
