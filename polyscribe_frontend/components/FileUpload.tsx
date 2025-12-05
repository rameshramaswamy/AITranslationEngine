"use client";

import { useState } from "react";
import { Upload, FileText, Loader2 } from "lucide-react";
import { apiClient } from "@/lib/api/client";
import { useRouter } from "next/navigation";

export default function FileUpload() {
  const [isDragOver, setIsDragOver] = useState(false);
  const [uploading, setUploading] = useState(false);
  const router = useRouter();

  const handleFile = async (file: File) => {
    setUploading(true);
    try {
      // 1. Request Presigned URL (Phase 2 Optimization)
      const { data: presigned } = await apiClient.post(
        "/jobs/upload-url",
        null,
        {
          params: {
            filename: file.name,
            file_type: file.type,
          },
        }
      );

      // 2. Upload Direct to Cloud (Form Data for AWS/MinIO)
      const formData = new FormData();
      Object.entries(presigned.fields).forEach(([key, value]) => {
        formData.append(key, value as string);
      });
      formData.append("file", file);

      await fetch(presigned.upload_url, {
        method: "POST",
        body: formData,
      });

      // 3. Trigger Job Processing
      const { data: job } = await apiClient.post(
        `/jobs/start/${presigned.job_id}`,
        null,
        {
          params: {
            s3_key: presigned.s3_key,
            source_lang: "English",
            target_lang: "Spanish",
          },
        }
      );

      // Redirect to Editor/Dashboard
      router.refresh();
    } catch (error) {
      alert("Upload Failed. Check console.");
      console.error(error);
    } finally {
      setUploading(false);
    }
  };

  return (
    <div
      className={`border-2 border-dashed rounded-lg p-10 text-center transition-colors ${
        isDragOver ? "border-blue-500 bg-blue-50" : "border-gray-300"
      }`}
      onDragOver={(e) => {
        e.preventDefault();
        setIsDragOver(true);
      }}
      onDragLeave={() => setIsDragOver(false)}
      onDrop={(e) => {
        e.preventDefault();
        setIsDragOver(false);
        if (e.dataTransfer.files?.[0]) handleFile(e.dataTransfer.files[0]);
      }}
    >
      {uploading ? (
        <div className="flex flex-col items-center">
          <Loader2 className="w-10 h-10 animate-spin text-blue-600 mb-2" />
          <p className="text-gray-600">Uploading to Secure Storage...</p>
        </div>
      ) : (
        <div className="flex flex-col items-center">
          <Upload className="w-12 h-12 text-gray-400 mb-4" />
          <p className="text-lg font-medium text-gray-700">
            Drag & Drop your Book (PDF/DOCX)
          </p>
          <p className="text-sm text-gray-500 mt-2">or click to browse</p>
          <input
            type="file"
            className="hidden"
            id="fileInput"
            onChange={(e) =>
              e.target.files?.[0] && handleFile(e.target.files[0])
            }
          />
          <label
            htmlFor="fileInput"
            className="mt-4 px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 cursor-pointer"
          >
            Select File
          </label>
        </div>
      )}
    </div>
  );
}
