import { ApiError, ensureCsrfToken, refreshAuthSession } from "./apiClient";

const baseURL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

async function postSseFetch({ path, body, signal }) {
  const csrfToken = await ensureCsrfToken();
  return fetch(`${baseURL}${path}`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      Accept: "text/event-stream, application/json",
      ...(csrfToken ? { "X-CSRFToken": csrfToken } : {}),
    },
    body: JSON.stringify(body),
    signal,
  });
}

/**
 * Stream Server-Sent Events over a POST fetch request with HttpOnly cookie auth + CSRF.
 */
export async function streamSsePost({ path, body, signal, onEvent }) {
  let response = await postSseFetch({ path, body, signal });

  if (response.status === 401) {
    await refreshAuthSession();
    response = await postSseFetch({ path, body, signal });
  }

  if (!response.ok) {
    let errorData = {};
    try {
      errorData = await response.json();
    } catch {
      errorData = {};
    }
    const errPayload = errorData?.error || {};
    throw new ApiError({
      code: errPayload.code || "AI_PROVIDER_ERROR",
      message: errPayload.message || `Request failed with status ${response.status}`,
      status: response.status,
      details: errPayload.details || {},
      requestId: errPayload.request_id || null,
    });
  }

  if (!response.body) {
    throw new ApiError({
      code: "STREAM_UNSUPPORTED",
      message: "Streaming response body is unavailable in this browser.",
      status: response.status,
    });
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  const processBlock = (rawBlock) => {
    const lines = rawBlock.split("\n");
    let eventName = "message";
    const dataLines = [];

    for (const line of lines) {
      if (line.startsWith("event:")) {
        eventName = line.slice(6).trim();
      } else if (line.startsWith("data:")) {
        dataLines.push(line.slice(5).trim());
      }
    }

    if (dataLines.length === 0) return;
    const rawData = dataLines.join("\n");
    let parsed = rawData;
    try {
      parsed = JSON.parse(rawData);
    } catch {
      // Leave plain text payload as string
    }
    onEvent?.({ event: eventName, data: parsed });
  };

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, "\n");
    let separatorIndex = buffer.indexOf("\n\n");
    while (separatorIndex !== -1) {
      const block = buffer.slice(0, separatorIndex);
      buffer = buffer.slice(separatorIndex + 2);
      if (block.trim()) {
        processBlock(block);
      }
      separatorIndex = buffer.indexOf("\n\n");
    }
  }

  if (buffer.trim()) {
    processBlock(buffer);
  }
}
