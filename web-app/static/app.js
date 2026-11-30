const camera = document.querySelector("#camera");
const preview = document.querySelector("#preview");
const placeholder = document.querySelector("#preview-placeholder");
const imageInput = document.querySelector("#image-input");
const startCameraButton = document.querySelector("#start-camera");
const captureButton = document.querySelector("#capture-photo");
const classifyButton = document.querySelector("#classify");
const clearImageButton = document.querySelector("#clear-image");
const message = document.querySelector("#message");
const historyContainer = document.querySelector("#history");
const statsContainer = document.querySelector("#stats");
const statsOverview = document.querySelector("#stats-overview");
const historySearch = document.querySelector("#history-search");
const historySort = document.querySelector("#history-sort");
const historyPagination = document.querySelector("#history-pagination");
const historyPrevious = document.querySelector("#history-previous");
const historyNext = document.querySelector("#history-next");
const historyPageInfo = document.querySelector("#history-page-info");

const historyPageSize = 10;
let historyPage = 1;
let historyRows = [];

// leave room for multipart form data under Flask's 10 MiB request limit
const maxFileSize = 9 * 1024 * 1024;
const allowedTypes = ["image/jpeg", "image/png", "image/webp"];

let stream = null;
let selectedFile = null;
let selectedSource = "upload";
let previewUrl = null;
let isClassifying = false;
let selectionVersion = 0;
let cameraRequestVersion = 0;
let cameraStarting = false;
let refreshVersion = 0;

function showMessage(text, isError = false) {
  message.textContent = text;
  message.classList.toggle("error", isError);
}

function stopCamera() {
  if (stream) {
    stream.getTracks().forEach((track) => track.stop());
    stream = null;
  }

  camera.srcObject = null;
  camera.hidden = true;
  captureButton.disabled = true;
}

function displayFile(file, source) {
  if (!allowedTypes.includes(file.type)) {
    showMessage("Please choose a JPG, PNG, or WebP image.", true);
      return;
  }
  
  if (file.size > maxFileSize) {
    showMessage("Please choose an image no larger than 10 MB.", true);
    return;
  }
  
  // invalidate any camera request that is still waiting for permission
  cameraRequestVersion += 1;
  stopCamera();
  
  if (previewUrl) {
    URL.revokeObjectURL(previewUrl);
  }
  
  selectionVersion += 1;
  selectedFile = file;
  clearImageButton.disabled = false;
  selectedSource = source;
  previewUrl = URL.createObjectURL(file);
  preview.src = previewUrl;
  preview.hidden = false;
  placeholder.hidden = true;
  
  // do not allow a second request while the first one is still running
  classifyButton.disabled = isClassifying;
  showMessage(
    isClassifying
      ? "Image selected. Waiting for the current classification to finish."
      : "Image ready to classify."
  );
}

startCameraButton.addEventListener("click", async () => {
  if (cameraStarting) return;
  
  if (!navigator.mediaDevices?.getUserMedia) {
    showMessage(
      "Camera access is unavailable. You can upload an image instead.",
      true
    );
    return;
  }
  
  cameraStarting = true;
  startCameraButton.disabled = true;
  
  const requestVersion = ++cameraRequestVersion;
  stopCamera();
  
  try {
    const newStream = await navigator.mediaDevices.getUserMedia({
      video: true,
    });
  
    // an upload or page exit may have happened while permission was pending
    if (requestVersion !== cameraRequestVersion) {
      newStream.getTracks().forEach((track) => track.stop());
      return;
    }
  
    stream = newStream;
    camera.srcObject = stream;
    camera.hidden = false;
    preview.hidden = true;
    placeholder.hidden = true;
    captureButton.disabled = false;
  
    // The previous image is no longer the active selection.
    selectionVersion += 1;
    selectedFile = null;
    clearImageButton.disabled = true;
    classifyButton.disabled = true;
  
    showMessage("Camera ready. Take a photo when you’re ready.");
  } catch (error) {
    if (requestVersion === cameraRequestVersion) {
      showMessage(
        "Could not access your camera. You can upload an image instead.",
        true
      );
    }
  } finally {
    cameraStarting = false;
    startCameraButton.disabled = false;
  }
});

clearImageButton.addEventListener("click", () => {
  cameraRequestVersion += 1;
  selectionVersion += 1;
  
  stopCamera();
  
  selectedFile = null;
  selectedSource = "upload";
  imageInput.value = "";
  
  if (previewUrl) {
    URL.revokeObjectURL(previewUrl);
    previewUrl = null;
  }
  
  preview.removeAttribute("src");
  preview.hidden = true;
  placeholder.hidden = false;
  clearImageButton.disabled = true;
  classifyButton.disabled = true;
  
  showMessage("Image cleared.");
});

captureButton.addEventListener("click", () => {
  if (!camera.videoWidth || !camera.videoHeight) {
    showMessage("The camera is still starting. Please try again.", true);
    return;
  }

  const canvas = document.createElement("canvas");
  canvas.width = camera.videoWidth;
  canvas.height = camera.videoHeight;
  canvas.getContext("2d").drawImage(camera, 0, 0);

  canvas.toBlob(
    (blob) => {
      if (!blob) {
        showMessage("Could not capture a photo. Please try again.", true);
        return;
      }

      const file = new File([blob], "webcam.jpg", { type: "image/jpeg" });
      displayFile(file, "webcam");
    },
    "image/jpeg",
    0.9
  );
});

imageInput.addEventListener("change", (event) => {
  const file = event.target.files[0];

  if (file) {
    displayFile(file, "upload");
  }

  // allow the same file to be selected again
  imageInput.value = "";
});

async function readResponse(response) {
  let data;

  try {
    data = await response.json();
  } catch (error) {
    throw new Error("The server returned an unexpected response.");
  }

  if (!response.ok) {
    throw new Error(data.error || "Something went wrong. Please try again.");
  }

  return data;
}

function displayResult(result) {
  const confidence = Number(result.confidence);

  if (!result.label || !Number.isFinite(confidence)) {
    throw new Error("The prediction response was incomplete.");
  }

  const percentage = Math.round(Math.max(0, Math.min(1, confidence)) * 100);
  document.querySelector("#result-label").textContent = result.label;
  document.querySelector("#result-confidence").textContent = `${percentage}%`;
  document.querySelector("#confidence-fill").style.width = `${percentage}%`;
  document.querySelector("#result-empty").hidden = true;
  document.querySelector("#result-content").hidden = false;
}

classifyButton.addEventListener("click", async () => {
  if (!selectedFile || isClassifying) return;
  
  const fileToClassify = selectedFile;
  const sourceToClassify = selectedSource;
  const requestSelectionVersion = selectionVersion;
  
  isClassifying = true;
  classifyButton.disabled = true;
  classifyButton.textContent = "Classifying…";
  showMessage("Analyzing your image. This may take a moment.");
  
  try {
    const formData = new FormData();
    formData.append("image", fileToClassify);
    formData.append("source", sourceToClassify);
  
    const response = await fetch("/api/classify", {
      method: "POST",
      body: formData,
    });
  
    const result = await readResponse(response);
  
    // only show this prediction if the same image is still selected
    if (requestSelectionVersion === selectionVersion) {
      displayResult(result);
      showMessage("Classification complete.");
    }
  
    // a successful classification is saved even if the selection changed
    await refreshDashboard();
  } catch (error) {
    if (requestSelectionVersion === selectionVersion) {
      showMessage(error.message || "Could not classify the image.", true);
    }
  } finally {
    isClassifying = false;
    classifyButton.disabled = !selectedFile;
    classifyButton.textContent = "Classify image ↗";
  
    if (requestSelectionVersion !== selectionVersion && selectedFile) {
      showMessage("Image ready to classify.");
    }
  }
});

function formatDate(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Date unavailable" : date.toLocaleString();
}

function renderHistory(rows) {
  if (!Array.isArray(rows)) {
    throw new Error("Unexpected history response.");
  }
  
  historyRows = rows;
  updateHistoryDisplay();
}
  
function updateHistoryDisplay() {
  historyContainer.replaceChildren();
  historyPagination.hidden = true;

  if (historyRows.length === 0) {
    historyContainer.textContent = "No detections yet. Try classifying an image.";
    return;
  }
  
  const query = historySearch.value.trim().toLowerCase();
  const filteredRows = historyRows.filter((item) =>
    String(item.label || "Unknown").toLowerCase().includes(query)
  );
  
  const timestamp = (item) => {
    const value = Date.parse(item.timestamp || item.predicted_at);
    return Number.isNaN(value) ? 0 : value;
  };
    
  if (historySort.value === "oldest") {
    filteredRows.sort((a, b) => timestamp(a) - timestamp(b));
  } else if (historySort.value === "confidence") {
    filteredRows.sort(
      (a, b) => (Number(b.confidence) || 0) - (Number(a.confidence) || 0)
    );
  } else {
    filteredRows.sort((a, b) => timestamp(b) - timestamp(a));
  }

  if (filteredRows.length === 0) {
    historyContainer.textContent = "No detections match your search.";
    return;
  }
  
  const pageCount = Math.ceil(filteredRows.length / historyPageSize);
  historyPage = Math.min(historyPage, pageCount);

  const start = (historyPage - 1) * historyPageSize;
  const pageRows = filteredRows.slice(start, start + historyPageSize);

  historyPagination.hidden = false;
  historyPrevious.disabled = historyPage === 1;
  historyNext.disabled = historyPage === pageCount;
  historyPageInfo.textContent = `Page ${historyPage} of ${pageCount} · ${filteredRows.length} detections`;

  pageRows.forEach((item) => {
    const row = document.createElement("div");
    row.className = "list-row";
  
    const details = document.createElement("div");
    const label = document.createElement("strong");
    const date = document.createElement("small");
    const confidence = document.createElement("span");
  
    label.textContent = item.label || "Unknown";
    date.textContent = formatDate(item.timestamp || item.predicted_at);
    confidence.className = "list-confidence";
  
    const value = Number(item.confidence);
    confidence.textContent = Number.isFinite(value)
      ? `${Math.round(value * 100)}%`
      : "—";
  
    details.append(label, date);
    row.append(details, confidence);
    historyContainer.append(row);
  });
}
  
historySearch.addEventListener("input", () => {
  historyPage = 1;
  updateHistoryDisplay();
});
  
historySort.addEventListener("change", () => {
  historyPage = 1;
  updateHistoryDisplay();
});
  
historyPrevious.addEventListener("click", () => {
  if (historyPage > 1) {
    historyPage -= 1;
    updateHistoryDisplay();
  }
});
  
historyNext.addEventListener("click", () => {
  historyPage += 1;
  updateHistoryDisplay();
});

function renderStats(rows) {
  statsContainer.replaceChildren();
  statsOverview.replaceChildren();
  statsOverview.hidden = true;

  if (!Array.isArray(rows)) {
    throw new Error("Unexpected statistics response.");
  }

  if (rows.length === 0) {
    statsContainer.textContent = "Statistics will appear after your first detection.";
    return;
  }

  const totalDetections = rows.reduce(
    (total, item) => total + Math.max(0, Number(item.count) || 0),
    0
  );

  const mostDetected = rows.reduce((best, item) =>
    (Number(item.count) || 0) > (Number(best.count) || 0) ? item : best
  );

  const summaries = [
    [totalDetections, "Total detections"],
    [rows.length, "Distinct labels"],
    [mostDetected.label || "Unknown", "Most detected"],
  ];

  summaries.forEach(([value, label]) => {
    const card = document.createElement("div");
    const valueElement = document.createElement("strong");
    const labelElement = document.createElement("span");

    card.className = "stat-summary";
    valueElement.textContent = value;
    labelElement.textContent = label;

    card.append(valueElement, labelElement);
    statsOverview.append(card);
  });

  statsOverview.hidden = false;
  const maxCount = Math.max(...rows.map((item) => Number(item.count) || 0), 1);

  rows.forEach((item) => {
    const count = Math.max(0, Number(item.count) || 0);
    const row = document.createElement("div");
    const heading = document.createElement("div");
    const label = document.createElement("strong");
    const total = document.createElement("span");
    const track = document.createElement("div");
    const fill = document.createElement("div");

    row.className = "stat-row";
    heading.className = "stat-heading";
    track.className = "stat-track";
    fill.className = "stat-fill";
    label.textContent = item.label || "Unknown";
    total.textContent = count;
    fill.style.width = `${(count / maxCount) * 100}%`;

    heading.append(label, total);
    track.append(fill);
    row.append(heading, track);
    statsContainer.append(row);
  });
}

async function loadSection(url, container, render, requestVersion) {
  try {
    const response = await fetch(url);
    const data = await readResponse(response);
  
    // ignore data from an older refresh
    if (requestVersion !== refreshVersion) return;
  
    render(data);
  } catch (error) {
    // an older failure should not replace a newer result either
    if (requestVersion !== refreshVersion) return;
      
    if (container === statsContainer) {
      statsOverview.replaceChildren();
      statsOverview.hidden = true;
    }

    if (container === historyContainer) {
      historyRows = [];
      historyPagination.hidden = true;
    }

    container.textContent = `Unable to load data: ${error.message}`;
  }
}
  
async function refreshDashboard() {
  const requestVersion = ++refreshVersion;
  
  await Promise.all([
    loadSection("/api/history", historyContainer, renderHistory, requestVersion),
    loadSection("/api/stats", statsContainer, renderStats, requestVersion),
  ]);
}

document.querySelector("#refresh").addEventListener("click", refreshDashboard);
window.addEventListener("pagehide", () => {
  cameraRequestVersion += 1;
  selectionVersion += 1;
  refreshVersion += 1;
  stopCamera();
  
  if (previewUrl) {
    URL.revokeObjectURL(previewUrl);
    previewUrl = null;
  }
});

refreshDashboard();