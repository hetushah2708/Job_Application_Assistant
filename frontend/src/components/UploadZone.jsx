import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";

const UploadZone = ({ onFileSelect }) => {
  const [selectedFile, setSelectedFile] = useState(null);

  const onDrop = useCallback(
    (acceptedFiles) => {
      const file = acceptedFiles[0];

      if (file) {
        setSelectedFile(file);
        onFileSelect(file);
      }
    },
    [onFileSelect]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "application/pdf": [".pdf"],
    },
    maxFiles: 1,
  });

  return (
    <div
      {...getRootProps()}
      className={`cursor-pointer rounded-3xl border p-8 text-center transition
      ${
        isDragActive
          ? "border-cyan-400 bg-cyan-400/10"
          : "border-white/10 bg-white/5"
      }`}
    >
      <input {...getInputProps()} />

      <div className="space-y-4">
        <div className="text-5xl">📄</div>

        <h3 className="text-xl font-semibold text-white">
          Upload your resume
        </h3>

        <p className="text-sm text-gray-400">
          Drag & drop PDF here
        </p>

        {selectedFile && (
          <div className="rounded-lg bg-emerald-500/20 p-3 text-emerald-300">
            {selectedFile.name}
          </div>
        )}
      </div>
    </div>
  );
};

export default UploadZone;