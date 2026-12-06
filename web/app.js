const form = document.getElementById('check-form');
const input = document.getElementById('url');
const button = document.getElementById('check-button');
const result = document.getElementById('result');
const signalPanel = document.getElementById('signal-panel');
const patternList = document.getElementById('patterns');

function showResult(type, title, message) {
  result.className = `result ${type}`;
  result.replaceChildren();
  const heading = document.createElement('strong');
  const text = document.createElement('p');
  heading.textContent = title;
  text.textContent = message;
  result.append(heading, text);
  result.hidden = false;
}

function showPatterns(patterns) {
  patternList.replaceChildren();
  for (const pattern of patterns) {
    const item = document.createElement('li');
    item.textContent = pattern;
    patternList.append(item);
  }
  signalPanel.hidden = patterns.length === 0;
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  button.disabled = true;
  result.hidden = true;
  signalPanel.hidden = true;
  try {
    const response = await fetch('/api/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url: input.value.trim() }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Could not check this URL');
    showResult(data.prediction,
      data.prediction === 'phishing' ? 'Looks like phishing' : 'Looks legitimate',
      data.note);
    showPatterns(data.patterns || []);
  } catch (error) {
    showResult('error', 'Could not check this URL', error.message || 'Try again.');
  } finally {
    button.disabled = false;
  }
});
