import { useState, useEffect } from "react";

export const useJobProgress = (jobId: string, initialPercent: number) => {
  const [percent, setPercent] = useState(initialPercent);
  const [message, setMessage] = useState("");
  const [status, setStatus] = useState("PROCESSING");

  useEffect(() => {
    if (!jobId || status === "COMPLETED") return;

    // Connect to Phase 2 WebSocket Endpoint
    const ws = new WebSocket(`ws://localhost:8000/api/v1/jobs/${jobId}/ws`);

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.percent) setPercent(data.percent);
        if (data.message) setMessage(data.message);

        if (data.percent === 100 || data.message === "COMPLETED") {
          setStatus("COMPLETED");
          ws.close();
        }
      } catch (e) {
        console.error("WS Parse Error", e);
      }
    };

    return () => {
      ws.close();
    };
  }, [jobId, status]);

  return { percent, message, status };
};
