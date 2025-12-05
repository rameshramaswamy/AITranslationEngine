"use client";

import { useEffect, useState } from "react";
import FileUpload from "@/components/FileUpload";
import { apiClient, Job } from "@/lib/api/client";
import { FileText, ExternalLink, CheckCircle, Clock } from "lucide-react";
import Link from "next/link";

// Component for a single row to encapsulate the Hook logic
const JobRow = ({ job }: { job: Job }) => {
  // Use custom hook for real-time updates
  // In a real app, you might not hook every row, but only active ones
  // For prototype, this visualizes the WebSocket power nicely
  const isLive = job.status === "PROCESSING" || job.status === "QUEUED";
  // Note: We would need to pass initial progress if available

  return (
    <div className="flex items-center justify-between p-4 bg-white border rounded-lg shadow-sm mb-3">
      <div className="flex items-center gap-4">
        <div
          className={`p-2 rounded-full ${
            job.status === "COMPLETED" ? "bg-green-100" : "bg-blue-100"
          }`}
        >
          <FileText
            className={`w-6 h-6 ${
              job.status === "COMPLETED" ? "text-green-600" : "text-blue-600"
            }`}
          />
        </div>
        <div>
          <h3 className="font-semibold text-gray-800">
            {job.id.slice(0, 8)}...pdf
          </h3>
          <p className="text-xs text-gray-500">
            Started: {new Date(job.created_at).toLocaleDateString()}
          </p>
        </div>
      </div>

      <div className="flex-1 mx-8">
        <div className="flex justify-between text-xs mb-1">
          <span className="font-medium text-gray-600">{job.status}</span>
          <span>{job.progress_percent}%</span>
        </div>
        <div className="w-full bg-gray-200 rounded-full h-2.5">
          <div
            className={`h-2.5 rounded-full ${
              job.status === "FAILED" ? "bg-red-500" : "bg-blue-600"
            }`}
            style={{ width: `${job.progress_percent}%` }}
          ></div>
        </div>
      </div>

      <Link
        href={`/editor/${job.id}`}
        className="px-4 py-2 text-sm text-blue-600 border border-blue-200 rounded hover:bg-blue-50 flex items-center gap-2"
      >
        <ExternalLink className="w-4 h-4" />
        {job.status === "COMPLETED" ? "View Result" : "Monitor"}
      </Link>
    </div>
  );
};

export default function Dashboard() {
  const [jobs, setJobs] = useState<Job[]>([]);

  const fetchJobs = async () => {
    // Requires GET /jobs endpoint (Mocking response for prototype if backend not ready)
    // const { data } = await apiClient.get('/jobs');
    // setJobs(data);

    // Mock Data for Demo
    setJobs([
      {
        id: "123-abc-456",
        file_name: "Harry_Potter.pdf",
        status: "PROCESSING",
        progress_percent: 45,
        created_at: new Date().toISOString(),
      },
      {
        id: "789-xyz-000",
        file_name: "Contracts_2024.docx",
        status: "COMPLETED",
        progress_percent: 100,
        created_at: new Date().toISOString(),
      },
    ]);
  };

  useEffect(() => {
    fetchJobs();
  }, []);

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-4xl mx-auto">
        <h1 className="text-3xl font-bold text-gray-900 mb-8">
          PolyScribe Dashboard
        </h1>

        <div className="bg-white p-6 rounded-xl shadow-sm mb-8">
          <h2 className="text-xl font-semibold mb-4">Start New Translation</h2>
          <FileUpload />
        </div>

        <h2 className="text-xl font-semibold mb-4 text-gray-800">
          Recent Jobs
        </h2>
        <div>
          {jobs.map((job) => (
            <JobRow key={job.id} job={job} />
          ))}
        </div>
      </div>
    </div>
  );
}
