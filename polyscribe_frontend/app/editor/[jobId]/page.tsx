"use client";

import { useEffect, useState } from "react";
import { apiClient } from "@/lib/api/client";
import { Save, Download, ArrowLeft } from "lucide-react";
import Link from "next/link";

export default function EditorPage({ params }: { params: { jobId: string } }) {
  const [chunks, setChunks] = useState<{ index: number; text: string }[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Fetch chunks using the HITL API
    apiClient
      .get(`/jobs/${params.jobId}/chunks`)
      .then((res) => setChunks(res.data.chunks))
      .catch((err) => console.error(err))
      .finally(() => setLoading(false));
  }, [params.jobId]);

  const handleSaveChunk = async (index: number, newText: string) => {
    try {
      await apiClient.put(`/jobs/${params.jobId}/chunks/${index}`, {
        chunk_index: index,
        new_text: newText,
      });
      // Optional: Show toast notification
    } catch (e) {
      alert("Failed to save changes");
    }
  };

  if (loading) return <div className="p-10">Loading Editor...</div>;

  return (
    <div className="min-h-screen bg-gray-100 flex flex-col">
      {/* Header */}
      <header className="bg-white border-b px-6 py-4 flex justify-between items-center sticky top-0 z-10">
        <div className="flex items-center gap-4">
          <Link href="/dashboard" className="text-gray-500 hover:text-gray-900">
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <h1 className="text-lg font-bold">
            Editor: {params.jobId.slice(0, 8)}
          </h1>
        </div>
        <button className="bg-green-600 text-white px-4 py-2 rounded flex items-center gap-2 hover:bg-green-700">
          <Download className="w-4 h-4" /> Export Final Book
        </button>
      </header>

      {/* Main Content */}
      <main className="flex-1 p-6 max-w-5xl mx-auto w-full space-y-6">
        {chunks.map((chunk) => (
          <div key={chunk.index} className="bg-white rounded-lg shadow p-6">
            <div className="flex justify-between items-center mb-2">
              <span className="text-xs font-bold text-gray-500 uppercase tracking-wide">
                Section {chunk.index + 1}
              </span>
              <button
                onClick={() => handleSaveChunk(chunk.index, chunk.text)}
                className="text-blue-600 text-sm flex items-center gap-1 hover:underline"
              >
                <Save className="w-3 h-3" /> Save Draft
              </button>
            </div>

            {/* The Editor Area */}
            <textarea
              className="w-full h-40 p-4 border rounded-md font-serif text-lg leading-relaxed focus:ring-2 focus:ring-blue-500 outline-none"
              value={chunk.text}
              onChange={(e) => {
                const newChunks = [...chunks];
                newChunks[chunk.index].text = e.target.value;
                setChunks(newChunks);
              }}
            />
          </div>
        ))}
      </main>
    </div>
  );
}
