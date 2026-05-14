import { useState } from "react";
import client from "../api/client";
import UploadZone from "../components/UploadZone";

const Home = () => {
  const [selectedFile, setSelectedFile] = useState(null);
  const [jobDescription, setJobDescription] = useState("");
  const [loading, setLoading] = useState(false);
  const [uploadResult, setUploadResult] = useState(null);
  const [analysisResult, setAnalysisResult] = useState(null);

  const canAnalyze = Boolean(
    selectedFile &&
    jobDescription.trim() &&
    !loading
  );

  const handleFileSelect = (file) => {
    setSelectedFile(file);
    setUploadResult(null);
    setAnalysisResult(null);
  };

  const handleAnalyze = async () => {
    if (!selectedFile) return;

    const formData = new FormData();

    formData.append(
      "file",
      selectedFile
    );

    setLoading(true);
    setUploadResult(null);
    setAnalysisResult(null);

    try {

      // Upload PDF first
      const uploadResponse =
        await client.post(
          "/upload-resume",
          formData
        );

      setUploadResult({
        status: "success",
        data: uploadResponse.data,
      });

      // Analyze workflow
      const analyzeResponse =
        await client.post(
          "/analyze",
          {
            resume_path:
              `uploads/${uploadResponse.data.filename}`,

            job_description:
              jobDescription
          }
        );

      setAnalysisResult({
        status: "success",
        data: analyzeResponse.data,
      });

    } catch (error) {

      const message =
        typeof error.response?.data?.detail === "string"
          ? error.response.data.detail
          : JSON.stringify(
              error.response?.data?.detail
            ) ||
            error.message ||
            "Unable to analyze application";

      setUploadResult({
        status: "error",
        message,
      });

      setAnalysisResult({
        status: "error",
        message,
      });

    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen bg-[linear-gradient(135deg,#020617_0%,#0f172a_48%,#312e81_100%)] text-white">

      <div className="relative mx-auto flex min-h-screen w-full max-w-6xl flex-col px-5 py-8 sm:px-8 lg:px-10">

        <header className="mb-8 flex flex-col gap-3 border-b border-white/10 pb-6 sm:mb-10">

          <p className="text-sm font-medium uppercase text-cyan-300">
            Resume intelligence
          </p>

          <div className="max-w-3xl">

            <h1 className="text-4xl font-bold tracking-tight text-white sm:text-5xl">
              AI Job Application Assistant
            </h1>

            <p className="mt-4 text-base leading-7 text-slate-300 sm:text-lg">
              Upload your resume and paste a job description
            </p>

          </div>

        </header>

        <section className="grid flex-1 gap-6 lg:grid-cols-[1fr_0.95fr]">

          <UploadZone
            onFileSelect={handleFileSelect}
          />

          <div className="flex flex-col rounded-lg border border-white/10 bg-white/[0.08] p-4 shadow-2xl shadow-black/25 backdrop-blur-2xl sm:p-6">

            <label
              htmlFor="job-description"
              className="text-sm font-semibold uppercase text-slate-300"
            >
              Job description
            </label>

            <textarea
              id="job-description"
              value={jobDescription}
              onChange={(event)=>
                setJobDescription(
                  event.target.value
                )
              }
              placeholder="Paste the job description here..."
              className="mt-4 min-h-72 flex-1 resize-none rounded-lg border border-white/10 bg-slate-950/55 p-4 text-sm leading-6 text-white outline-none transition placeholder:text-slate-500"
            />

            <button
              type="button"
              onClick={handleAnalyze}
              disabled={!canAnalyze}
              className="mt-5 rounded-lg bg-cyan-300 px-6 py-3 font-bold text-slate-950 disabled:bg-slate-600"
            >

              {loading
                ? "Analyzing..."
                : "Analyze"}

            </button>

            {uploadResult?.status==="success" && (

              <div className="mt-5 rounded-lg border border-emerald-300/25 bg-emerald-300/10 p-4">

                <p className="font-bold">
                  Resume uploaded successfully
                </p>

                <p>
                  {uploadResult.data.filename}
                </p>

                <p>
                  {uploadResult.data.size}
                  bytes
                </p>

              </div>

            )}

            {uploadResult?.status==="error" && (

              <div className="mt-5 rounded-lg border border-red-300/25 bg-red-300/10 p-4">

                {uploadResult.message}

              </div>

            )}

            {analysisResult?.status==="success" && (

              <div className="mt-5 rounded-lg border border-white/10 bg-slate-950/40 p-4">

                <div className="flex items-center justify-between">

                  <p className="font-bold">
                    Compatibility Score
                  </p>

                  <div className="rounded-lg bg-cyan-400/20 px-4 py-2 text-2xl font-bold">

                    {
                      analysisResult.data
                      .match_result
                      .compatibility_score
                    }%

                  </div>

                </div>

                <div className="mt-5">

                  <p className="text-emerald-300 font-semibold">
                    Matched Skills
                  </p>

                  <div className="mt-3 flex flex-wrap gap-2">

                    {analysisResult.data
                    .match_result
                    .matched_skills
                    ?.map(skill=>(

                      <span
                        key={skill}
                        className="rounded-lg bg-emerald-500/20 px-3 py-1 text-sm"
                      >
                        {skill}
                      </span>

                    ))}

                  </div>

                </div>

                <div className="mt-5">

                  <p className="text-red-300 font-semibold">
                    Missing Skills
                  </p>

                  <div className="mt-3 flex flex-wrap gap-2">

                    {analysisResult.data
                    .match_result
                    .missing_skills
                    ?.map(skill=>(

                      <span
                        key={skill}
                        className="rounded-lg bg-red-500/20 px-3 py-1 text-sm"
                      >
                        {skill}
                      </span>

                    ))}

                  </div>

                </div>

              </div>

            )}

          </div>

        </section>

      </div>

    </main>
  );
};

export default Home;