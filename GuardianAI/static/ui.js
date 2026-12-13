'use strict';
const $ = id => document.getElementById(id);
const fields = ['exit_requested', 'exit_observed', 'pickup_verified', 'staff_release_confirmed', 'help_requested', 'camera_available'];
const labels = { normal: 'Normal — no additional alert', verify: 'Verification required', urgent_review: 'Urgent — notify security' };
const cases = {
  normal: [1, 0, 1, 1, 0, 1],
  verify: [1, 0, 0, 0, 0, 1],
  exit: [1, 1, 0, 0, 0, 1],
  offline: [0, 0, -1, 0, 0, 0]
};
let history = [], last = null, sequence = 0, stream = null, detectTimer = null;
let detectBusy = false, cameraSession = 0, cameraStarting = false;
let personPresent = false, clearStreak = 0, snapshotBusy = false, lastSnapshotAt = 0;
let previousCentre = null, seenLeftSide = false, crossingBusy = false, lastCrossingAt = 0;

function eventData() {
  return Object.fromEntries(fields.map(key => [key, key === 'pickup_verified' ? Number($(key).value) : Number($(key).checked)]));
}
function displayDecision(result) {
  last = result;
  $('decision').className = 'panel decision ' + result.decision;
  $('verdict').textContent = labels[result.decision];
  $('reason').textContent = result.reason;
  $('raw').textContent = 'Decision tree: ' + result.model_prediction + (result.safety_override ? ' · Safety override applied' : ' · Safety rules checked');
  $('record').disabled = false;
}
function addLog(result, prefix = '') {
  history.unshift({ time: new Date().toLocaleTimeString(), decision: result.decision, reason: (prefix ? prefix + ' — ' : '') + result.reason });
  renderLog();
}
function renderLog() {
  const body = $('history'); body.replaceChildren();
  for (const item of history) {
    const row = document.createElement('tr');
    for (const value of [item.time, labels[item.decision], item.reason]) {
      const cell = document.createElement('td'); cell.textContent = value; row.append(cell);
    }
    body.append(row);
  }
  $('count').textContent = history.filter(item => item.decision !== 'normal').length;
}
async function evaluate() {
  const current = ++sequence;
  const data = eventData();
  $('record').disabled = true;
  $('verdict').textContent = 'Evaluating event…';
  $('decision').className = 'panel decision';
  $('reason').textContent = 'Processing event information.';
  $('raw').textContent = '';
  try {
    const response = await fetch('/api/predict', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
    const result = await response.json();
    if (current !== sequence) return null;
    if (!response.ok) throw Error(result.error || 'Decision request failed.');
    displayDecision(result);
    return result;
  } catch (error) {
    if (current !== sequence) return null;
    $('decision').className = 'panel decision urgent_review';
    $('verdict').textContent = 'Decision service unavailable';
    $('reason').textContent = 'Staff must check manually. ' + (data.help_requested ? 'SOS was requested; follow the appropriate safety procedure.' : 'Do not rely on this prototype.');
    return null;
  }
}
function setCase(name) {
  cases[name].forEach((value, index) => {
    const element = $(fields[index]);
    if (element.tagName === 'SELECT') element.value = String(value);
    else element.checked = Boolean(value);
  });
  evaluate().then(result => { if (result) addLog(result, 'Scenario: ' + name); });
}
fields.forEach(key => $(key).addEventListener('change', () => evaluate()));
document.querySelectorAll('[data-case]').forEach(button => button.addEventListener('click', () => setCase(button.dataset.case)));
$('reset').onclick = () => {
  setCase('normal');
  $('exit_observed').checked = false;
  $('humanReviewStatus').textContent = 'No pending event for review.';
  $('acknowledge').disabled = true;
};
$('record').onclick = () => { if (last) addLog(last, 'Manually recorded'); };
$('acknowledge').onclick = () => {
  $('humanReviewStatus').textContent = 'Staff review acknowledged at ' + new Date().toLocaleTimeString() + '. This acknowledgement does not certify that an incident occurred.';
  $('acknowledge').disabled = true;
};

$('sos').onclick = triggerSOS;
async function triggerSOS() {
  $('help_requested').checked = true;
  const decision = await evaluate();
  if (decision) addLog(decision, 'Manual SOS button');
  const button = $('sos'); button.disabled = true;
  $('sosStatus').textContent = 'Sending demonstration SOS email…';
  try {
    const response = await fetch('/api/sos', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
    const result = await response.json();
    if (!response.ok) throw Error(result.message || result.error || 'Email send failed.');
    $('sosStatus').textContent = 'SOS demonstration email sent to ' + result.recipient + '.';
  } catch (error) {
    $('sosStatus').textContent = 'SOS is shown on the dashboard, but email was not sent: ' + error.message;
  } finally { button.disabled = false; }
}
async function emailStatus() {
  try {
    const response = await fetch('/api/email-status'); const result = await response.json();
    $('sosStatus').textContent = result.configured
      ? 'Gmail OAuth files found. Notifications are addressed to ' + result.recipient + '.'
      : 'Gmail not authorized. Complete START_GMAIL_OAUTH.bat setup.';
  } catch { $('sosStatus').textContent = 'Gmail authorization status unavailable.'; }
}
$('export').onclick = () => {
  const quote = value => '"' + String(value).replaceAll('"', '""') + '"';
  const csv = ['time,decision,reason', ...history.map(item => [item.time, item.decision, item.reason].map(quote).join(','))].join('\n');
  const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }));
  const anchor = document.createElement('a'); anchor.href = url; anchor.download = 'guardianai-session.csv'; anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
};
async function metrics() {
  try {
    const response = await fetch('/api/report'); if (!response.ok) throw Error();
    const report = await response.json(); $('engine').textContent = 'Active'; $('samples').textContent = report.rows;
    const box = $('metrics'); box.replaceChildren();
    for (const [key, value] of [
      ['Training split', report.train_rows + ' events'], ['Held-out split', report.test_rows + ' events'],
      ['Synthetic test accuracy', (100 * report.accuracy).toFixed(1) + '%'],
      ['Urgent recall', (100 * report.classification_report.urgent_review.recall).toFixed(1) + '%']
    ]) {
      const row = document.createElement('div'); row.className = 'metric';
      const label = document.createElement('span'); label.textContent = key;
      const val = document.createElement('strong'); val.textContent = value; row.append(label, val); box.append(row);
    }
  } catch { $('engine').textContent = 'Offline'; $('metrics').textContent = 'Evaluation data unavailable.'; }
}

const capture = document.createElement('canvas');
const snapshotCapture = document.createElement('canvas');
function clearOverlay() { const canvas = $('overlay'); canvas.getContext('2d').clearRect(0, 0, canvas.width, canvas.height); }
function drawBoxes(boxes) {
  const video = $('video'), canvas = $('overlay');
  canvas.width = video.videoWidth; canvas.height = video.videoHeight;
  const context = canvas.getContext('2d');
  if ($('armExitMonitor').checked) {
    const x = canvas.width * 0.5;
    context.save(); context.strokeStyle = '#f2c66d'; context.fillStyle = '#f2c66d'; context.lineWidth = 3;
    context.setLineDash([10, 7]); context.beginPath(); context.moveTo(x, 0); context.lineTo(x, canvas.height); context.stroke();
    context.setLineDash([]); context.font = 'bold 14px sans-serif'; context.fillText('DEMO EXIT LINE →', Math.min(x + 7, canvas.width - 145), 22); context.restore();
  }
  context.lineWidth = 3; context.strokeStyle = '#5ee0c2'; context.fillStyle = '#5ee0c2'; context.font = '16px sans-serif';
  for (const [x, y, width, height] of boxes) {
    context.strokeRect(x * canvas.width, y * canvas.height, width * canvas.width, height * canvas.height);
    context.fillText('Person (estimate)', x * canvas.width + 3, Math.max(17, y * canvas.height - 4));
  }
}
function delay(ms) { return new Promise(resolve => setTimeout(resolve, ms)); }
async function saveCurrentFrame(session, force = false) {
  const video = $('video');
  if (session !== cameraSession || !stream || (!force && (!$('detect').checked || !$('saveSnapshots').checked)) || !video.videoWidth) {
    throw Error('Snapshot saving is off or the webcam is unavailable.');
  }
  const width = Math.min(640, video.videoWidth), height = Math.round(video.videoHeight * width / video.videoWidth);
  snapshotCapture.width = width; snapshotCapture.height = height;
  snapshotCapture.getContext('2d').drawImage(video, 0, 0, width, height);
  const blob = await new Promise(resolve => snapshotCapture.toBlob(resolve, 'image/jpeg', 0.82));
  if (!blob) throw Error('Could not prepare a snapshot image.');
  const response = await fetch('/api/snapshot', { method: 'POST', headers: { 'Content-Type': 'image/jpeg' }, body: blob });
  const result = await response.json(); if (!response.ok) throw Error(result.error || 'Snapshot save failed.');
  return result.filename;
}
async function capturePair(session, force = false) {
  if (snapshotBusy) return;
  snapshotBusy = true;
  try {
    const first = await saveCurrentFrame(session, force); lastSnapshotAt = Date.now();
    $('snapshotStatus').textContent = 'Saved first picture: ' + first + '. Taking the second picture in one second…';
    await delay(1000);
    const second = await saveCurrentFrame(session, force); lastSnapshotAt = Date.now();
    await refreshSnapshots(); $('snapshotStatus').textContent = 'Saved two pictures: ' + first + ' and ' + second;
  } catch (error) {
    $('snapshotStatus').textContent = 'Snapshot pair incomplete: ' + error.message;
    await refreshSnapshots();
  } finally { snapshotBusy = false; }
}
async function refreshSnapshots() {
  try {
    const response = await fetch('/api/snapshots'); if (!response.ok) throw Error();
    const data = await response.json(); $('snapshotCount').textContent = data.count + (data.count === 1 ? ' saved image' : ' saved images');
    $('clearSnapshots').disabled = data.count === 0;
    const gallery = $('snapshotList'); gallery.replaceChildren();
    if (!data.items.length) { const empty = document.createElement('p'); empty.className = 'muted'; empty.textContent = 'No snapshots saved yet.'; gallery.append(empty); return; }
    for (const item of data.items) {
      const card = document.createElement('div'); card.className = 'snapshot-item';
      const image = document.createElement('img'); image.src = '/snapshots/' + encodeURIComponent(item.name); image.alt = 'Locally saved demonstration snapshot'; image.loading = 'lazy';
      const caption = document.createElement('span'); caption.textContent = item.name; card.append(image, caption); gallery.append(card);
    }
  } catch { $('snapshotCount').textContent = 'Snapshot folder unavailable'; }
}
$('saveSnapshots').onchange = () => {
  personPresent = false; clearStreak = 0;
  $('snapshotStatus').textContent = $('saveSnapshots').checked
    ? 'Auto-save ON. A newly detected person triggers a pair of timestamped snapshots.'
    : 'Auto-save OFF. Existing images remain in Snapshots until deleted.';
};
$('clearSnapshots').onclick = async () => {
  if (!window.confirm('Delete all saved JPG snapshots from GuardianAI/Snapshots?')) return;
  $('clearSnapshots').disabled = true;
  try {
    const response = await fetch('/api/snapshots/clear', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
    const result = await response.json(); if (!response.ok) throw Error(result.error || 'Delete failed.');
    $('snapshotStatus').textContent = 'Deleted ' + result.deleted + ' snapshots.'; await refreshSnapshots();
  } catch (error) { $('snapshotStatus').textContent = 'Could not delete snapshots: ' + error.message; await refreshSnapshots(); }
};
$('manualSnapshot').onclick = () => {
  if (!stream) { $('snapshotStatus').textContent = 'Start the webcam before capturing a test pair.'; return; }
  $('snapshotStatus').textContent = 'Capturing a manual test pair; this does not indicate that the detector identified a person.';
  capturePair(cameraSession, true);
};

function updateMonitorControls() {
  const canArm = Boolean(stream && $('detect').checked && $('demoConsent').checked);
  $('armExitMonitor').disabled = !canArm;
  if (!canArm && $('armExitMonitor').checked) { $('armExitMonitor').checked = false; $('autoUrgentEmail').checked = false; }
  $('autoUrgentEmail').disabled = !$('armExitMonitor').checked;
  $('simulateCrossing').disabled = !$('armExitMonitor').checked;
  $('exitMonitorStatus').textContent = $('armExitMonitor').checked
    ? 'ARMED: a possible left-to-right crossing of the centre line will be sent to the decision model. Human review remains required.'
    : 'Not armed. Start the camera, enable detection, and confirm the adult-demo notice before arming.';
  if ($('armExitMonitor').checked) { previousCentre = null; seenLeftSide = false; }
}
$('demoConsent').onchange = updateMonitorControls;
$('armExitMonitor').onchange = () => {
  previousCentre = null; seenLeftSide = false; clearStreak = 0;
  if (!$('armExitMonitor').checked) $('autoUrgentEmail').checked = false;
  updateMonitorControls();
};

function detectBoundaryCrossing(boxes) {
  if (!boxes.length) {
    clearStreak += 1;
    if (clearStreak >= 3) { previousCentre = null; seenLeftSide = false; personPresent = false; }
    return false;
  }
  clearStreak = 0;
  // Use the largest current detection for a one-volunteer classroom demo.
  const largest = boxes.reduce((best, box) => box[2] * box[3] > best[2] * best[3] ? box : best, boxes[0]);
  const centre = { x: largest[0] + largest[2] / 2, y: largest[1] + largest[3] / 2 };
  if (centre.x < 0.44) seenLeftSide = true;
  const crossed = Boolean(seenLeftSide && centre.x > 0.56 && previousCentre && Math.abs(previousCentre.y - centre.y) < 0.35);
  previousCentre = centre;
  if (crossed) { seenLeftSide = false; previousCentre = null; }
  return crossed;
}

async function processAutomaticCrossing(source = 'Camera virtual exit-line crossing') {
  const now = Date.now();
  if (crossingBusy || now - lastCrossingAt < 12000) return;
  crossingBusy = true; lastCrossingAt = now;
  $('exit_observed').checked = true; $('camera_available').checked = true;
  $('humanReviewStatus').textContent = 'Possible demo exit-line crossing detected. Awaiting staff review.';
  $('acknowledge').disabled = false;
  $('exitMonitorStatus').textContent = source + ' detected. Classifying the event…';
  try {
    const payload = { event: eventData(), send_email: Boolean($('autoUrgentEmail').checked) };
    const response = await fetch('/api/automatic-event', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
    const result = await response.json(); if (!response.ok) throw Error(result.error || 'Automatic event classification failed.');
    displayDecision(result.decision);
    addLog(result.decision, source);
    $('humanReviewStatus').textContent = 'Staff review required. Use Acknowledge staff review after checking the staged event.';
    $('exitMonitorStatus').textContent = source + ' classified as ' + result.decision.decision + '. A human must review it.';
    if (result.email && result.email.attempted) {
      $('sosStatus').textContent = result.email.message;
    } else if (result.decision.decision === 'urgent_review' && $('autoUrgentEmail').checked) {
      $('sosStatus').textContent = result.email.message;
    } else if (result.decision.decision !== 'urgent_review') {
      $('sosStatus').textContent = 'No automatic email: the event did not reach urgent-review status.';
    }
    if ($('saveSnapshots').checked && Date.now() - lastSnapshotAt > 12000) capturePair(cameraSession);
  } catch (error) {
    $('exitMonitorStatus').textContent = 'Crossing detected but event processing failed: ' + error.message;
    $('humanReviewStatus').textContent = 'Manual staff review required because the automatic event service failed.';
  } finally { crossingBusy = false; }
}
$('simulateCrossing').onclick = () => processAutomaticCrossing('Simulated test crossing');

async function detect() {
  if (!stream || !$('detect').checked || detectBusy || !$('video').videoWidth) return;
  detectBusy = true; const session = cameraSession;
  try {
    const video = $('video'); capture.width = Math.min(640, video.videoWidth); capture.height = Math.round(video.videoHeight * capture.width / video.videoWidth);
    capture.getContext('2d').drawImage(video, 0, 0, capture.width, capture.height);
    const blob = await new Promise(resolve => capture.toBlob(resolve, 'image/jpeg', 0.75));
    if (!blob || session !== cameraSession || !$('detect').checked) return;
    const response = await fetch('/api/detect', { method: 'POST', headers: { 'Content-Type': 'image/jpeg' }, body: blob });
    const result = await response.json(); if (session !== cameraSession || !$('detect').checked) return;
    if (!response.ok) throw Error(result.error || 'Person detection failed.');
    const boxes = Array.isArray(result.boxes) ? result.boxes : [];
    drawBoxes(boxes);
    $('cameraNote').textContent = boxes.length + ' possible person detection(s). The model does not identify people or infer intent.';
    if (boxes.length > 0) {
      if (!personPresent) {
        personPresent = true;
        if ($('saveSnapshots').checked && !snapshotBusy && Date.now() - lastSnapshotAt > 15000) capturePair(session);
      }
    }
    if ($('armExitMonitor').checked && detectBoundaryCrossing(boxes)) {
      previousCentre = null;
      await processAutomaticCrossing();
    } else if (!$('armExitMonitor').checked && !boxes.length) {
      clearStreak += 1; if (clearStreak >= 3) personPresent = false;
    }
  } catch (error) {
    if (session === cameraSession) {
      $('cameraNote').textContent = 'Person detection unavailable: ' + error.message;
      stopDetection();
    }
  } finally { detectBusy = false; }
}
function stopDetection() {
  clearInterval(detectTimer); detectTimer = null;
  $('detect').checked = false; $('saveSnapshots').checked = false; $('saveSnapshots').disabled = true;
  $('armExitMonitor').checked = false; $('autoUrgentEmail').checked = false; $('demoConsent').checked = false;
  $('demoConsent').disabled = true; $('armExitMonitor').disabled = true; $('autoUrgentEmail').disabled = true; $('simulateCrossing').disabled = true;
  personPresent = false; clearStreak = 0; previousCentre = null; seenLeftSide = false; clearOverlay(); updateMonitorControls();
  $('snapshotStatus').textContent = 'Auto-save is off. Existing snapshots remain in the Snapshots folder.';
}
$('detect').onchange = () => {
  if ($('detect').checked) {
    $('saveSnapshots').disabled = false; $('demoConsent').disabled = false;
    personPresent = false; clearStreak = 0; previousCentre = null; seenLeftSide = false;
    detectTimer = setInterval(detect, 1000); detect();
    $('cameraNote').textContent = 'Person detection enabled. For exit-line demo, confirm adult consent and arm the monitor.';
  } else {
    stopDetection(); $('cameraNote').textContent = 'Detection off. Live camera preview only.';
  }
  updateMonitorControls();
};
$('saveSnapshots').onchange = () => {
  personPresent = false; clearStreak = 0;
  $('snapshotStatus').textContent = $('saveSnapshots').checked
    ? 'Auto-save ON. A newly detected person triggers two local timestamped snapshots.'
    : 'Auto-save OFF. Existing images remain in Snapshots until deleted.';
};
$('start').onclick = async () => {
  if (stream || cameraStarting) return;
  cameraStarting = true; $('start').disabled = true;
  try {
    if (!navigator.mediaDevices?.getUserMedia) throw Error('Camera permission API unavailable. Open localhost in Chrome or Edge.');
    stream = await navigator.mediaDevices.getUserMedia({ video: { width: { ideal: 640 }, height: { ideal: 480 } }, audio: false });
    cameraSession++; $('video').srcObject = stream; $('video').style.display = 'block'; $('placeholder').style.display = 'none';
    $('stop').disabled = false; $('detect').disabled = false; $('saveSnapshots').disabled = true; $('manualSnapshot').disabled = false;
    $('demoConsent').disabled = true; $('armExitMonitor').disabled = true; $('autoUrgentEmail').disabled = true;
    $('camstatus').textContent = 'Webcam active'; $('cameraNote').textContent = 'Preview active. Enable person detection separately.';
    $('camera_available').checked = true;
    stream.getVideoTracks().forEach(track => track.addEventListener('ended', () => { if (stream) stopCamera(); }));
    evaluate();
  } catch (error) {
    $('cameraNote').textContent = 'Camera unavailable: ' + error.message; $('camera_available').checked = false; $('camstatus').textContent = 'Camera unavailable'; evaluate();
  } finally { cameraStarting = false; $('start').disabled = Boolean(stream); }
};
function stopCamera() {
  cameraSession++; stopDetection(); const oldStream = stream; stream = null;
  if (oldStream) oldStream.getTracks().forEach(track => track.stop());
  $('video').srcObject = null; $('video').style.display = 'none'; $('placeholder').style.display = 'grid';
  $('start').disabled = false; $('stop').disabled = true; $('detect').disabled = true; $('saveSnapshots').disabled = true;
  $('manualSnapshot').disabled = true; $('camstatus').textContent = 'Camera stopped';
  $('cameraNote').textContent = 'Camera stopped. Staff must verify manually or choose a simulated scenario.';
  $('camera_available').checked = false; evaluate();
}
$('stop').onclick = stopCamera;
window.addEventListener('pagehide', () => { stopDetection(); if (stream) stream.getTracks().forEach(track => track.stop()); });
metrics(); evaluate(); emailStatus(); refreshSnapshots();
