import { useState } from "react";
import client from "../api/client";
import UploadZone from "../components/UploadZone";

const uniqueList = (items) => {
  const seen = new Set();

  return (items || []).filter((item) => {
    const key = String(item).trim().toLowerCase();

    if (!key || seen.has(key)) {
      return false;
    }

    seen.add(key);
    return true;
  });
};

const buildDashboardInsights = (analysisResult) => {
  const data = analysisResult?.data || {};
  const resumeData = data.resume_data || {};
  const jdData = data.jd_data || {};
  const matchResult = data.match_result || {};
  const gapAnalysis = data.gap_analysis || {};

  const score = matchResult.compatibility_score ?? 0;

  const matchedSkills = uniqueList(
    matchResult.matched_skills
  );

  const missingSkills = uniqueList(
    matchResult.missing_skills
  );

  const strengths =
    uniqueList(gapAnalysis.strengths);

  const weaknesses =
    uniqueList(gapAnalysis.weaknesses);

  const recommendations =
    uniqueList(
      gapAnalysis.recommendations
    );

  return {
    score,
    matchedSkills,
    missingSkills,
    strengths,
    weaknesses,
    recommendations,
    resumeData,
    jdData,
  };
};

const tabs = [
  "Analysis",
  "Cover Letter",
  "Bullet Rewriter",
];

const Home = () => {
  const [selectedFile, setSelectedFile] =
    useState(null);

  const [jobDescription, setJobDescription] =
    useState("");

  const [loading, setLoading] =
    useState(false);

  const [uploadResult, setUploadResult] =
    useState(null);

  const [analysisResult, setAnalysisResult] =
    useState(null);

  const [activeTab, setActiveTab] =
    useState("Analysis");

  const [coverLetterLoading, setCoverLetterLoading] =
    useState(false);

  const [coverLetterResult, setCoverLetterResult] =
    useState(null);

  const [bulletText, setBulletText] =
    useState("");

  const [bulletLoading, setBulletLoading] =
    useState(false);

  const [bulletResult, setBulletResult] =
    useState(null);

  const canAnalyze =
    Boolean(selectedFile && jobDescription.trim()) &&
    !loading;

  const dashboard =
    buildDashboardInsights(analysisResult);

  const handleAnalyze = async () => {
    if (!selectedFile) return;

    const formData = new FormData();

    formData.append("file", selectedFile);

    setLoading(true);

    setUploadResult(null);
    setAnalysisResult(null);

    try {
      const uploadResponse =
        await client.post(
          "/upload-resume",
          formData,
          {
            headers: {
              "Content-Type":
                "multipart/form-data",
            },
          }
        );

      setUploadResult({
        status: "success",
        data: uploadResponse.data,
      });

      const analyzeResponse =
        await client.post("/analyze", {
          resume_path: `uploads/${uploadResponse.data.filename}`,
          job_description: jobDescription,
        });

      setAnalysisResult({
        status: "success",
        data: analyzeResponse.data,
      });
    } catch (error) {
      const message =
        error.response?.data?.detail ||
        error.message ||
        "Unable to analyze application.";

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

  const handleGenerateCoverLetter =
    async () => {
      setCoverLetterLoading(true);

      setCoverLetterResult(null);

      try {
        const response =
          await client.post(
            "/generate-cover-letter",
            {
              candidate_name:
                selectedFile?.name
                  ?.replace(/\.pdf$/i, "")
                  ?.replace(/[_-]/g, " ")
                  ?.replace(
                    /\b\w/g,
                    (char) => char.toUpperCase()
                  ) || "Candidate",

              role:
                dashboard.jdData
                  ?.role_title ||
                "Target Role",

              company:
                dashboard.jdData
                  ?.company ||
                "Target Company",

              skills: uniqueList([
                ...(dashboard.resumeData
                  ?.skills || []),
                ...(dashboard.matchedSkills ||
                  []),
              ]).slice(0, 10),

              projects:
                dashboard.resumeData
                  ?.projects || [],
            }
          );

        setCoverLetterResult({
          status: "success",
          text: response.data.cover_letter,
        });
      } catch (error) {
        setCoverLetterResult({
          status: "error",
          message:
            error.response?.data?.detail ||
            error.message ||
            "Unable to generate cover letter.",
        });
      } finally {
        setCoverLetterLoading(false);
      }
    };

  const handleRewriteBullet =
    async () => {
      if (!bulletText.trim()) return;

      setBulletLoading(true);

      setBulletResult(null);

      try {
        const response =
          await client.post(
            "/rewrite-bullet",
            {
              bullet: bulletText,
              job_keywords:
                dashboard.missingSkills,
            }
          );

        setBulletResult({
          status: "success",
          original: response.data.original,
          rewritten: response.data.rewritten,
        });
      } catch (error) {
        setBulletResult({
          status: "error",
          message:
            error.response?.data?.detail ||
            error.message ||
            "Unable to rewrite bullet.",
        });
      } finally {
        setBulletLoading(false);
      }
    };

  return (
    <main className="min-h-screen bg-[linear-gradient(135deg,#020617_0%,#0f172a_46%,#312e81_100%)] text-white">

      <div className="mx-auto max-w-7xl px-6 py-8">

        <div className="mb-8 border-b border-white/10 pb-6">

          <p className="text-sm font-medium uppercase text-cyan-300">
            Resume Intelligence
          </p>

          <h1 className="mt-3 text-5xl font-bold">
            AI Job Application Assistant
          </h1>

          <p className="mt-4 text-slate-300">
            Upload your resume and paste a
            job description
          </p>

        </div>

        <div className="grid gap-6 xl:grid-cols-[0.9fr_1.1fr]">

          <div className="space-y-6">

            <UploadZone
              onFileSelect={setSelectedFile}
            />

            <div className="rounded-xl border border-white/10 bg-white/[0.08] p-5">

              <label className="text-sm font-semibold uppercase text-slate-300">
                Job Description
              </label>

              <textarea
                value={jobDescription}
                onChange={(e) =>
                  setJobDescription(
                    e.target.value
                  )
                }
                placeholder="Paste job description here..."
                className="mt-4 min-h-64 w-full rounded-xl border border-white/10 bg-slate-950/55 p-4 outline-none"
              />

              <button
                onClick={handleAnalyze}
                disabled={!canAnalyze}
                className="mt-5 w-full rounded-xl bg-cyan-300 py-3 font-bold text-slate-950"
              >
                {loading
                  ? "Analyzing..."
                  : "Analyze"}
              </button>

              {uploadResult?.status ===
                "success" && (
                <div className="mt-5 rounded-xl border border-emerald-300/20 bg-emerald-300/10 p-4">

                  <p className="font-bold">
                    Resume uploaded successfully
                  </p>

                  <p className="mt-2">
                    {
                      uploadResult.data
                        .filename
                    }
                  </p>

                  <p>
                    {
                      uploadResult.data
                        .size
                    }{" "}
                    bytes
                  </p>

                </div>
              )}

              {uploadResult?.status ===
                "error" && (
                <div className="mt-5 rounded-xl border border-red-300/20 bg-red-300/10 p-4">
                  {uploadResult.message}
                </div>
              )}

            </div>

          </div>

          <div className="space-y-6">

            <div className="flex gap-3">

              {tabs.map((tab) => (
                <button
                  key={tab}
                  onClick={() =>
                    setActiveTab(tab)
                  }
                  className={`rounded-lg px-4 py-2 text-sm font-bold ${
                    activeTab === tab
                      ? "bg-cyan-300 text-slate-950"
                      : "border border-white/10 bg-white/[0.08]"
                  }`}
                >
                  {tab}
                </button>
              ))}

            </div>

            {activeTab ===
              "Analysis" && (
              <div className="space-y-6">

                <div className="rounded-xl border border-white/10 bg-white/[0.08] p-6">

                  <div className="flex items-center justify-between">

                    <div>

                      <p className="text-sm uppercase text-slate-400">
                        Compatibility Score
                      </p>

                      <h2 className="mt-2 text-4xl font-black">
                        {dashboard.score}%
                      </h2>

                    </div>

                    <div className="text-right">

                      <p className="text-sm text-slate-400">
                        Matched Skills
                      </p>

                      <h3 className="mt-2 text-2xl font-bold">
                        {
                          dashboard
                            .matchedSkills
                            .length
                        }
                      </h3>

                    </div>

                  </div>

                </div>

                <div className="rounded-xl border border-white/10 bg-white/[0.08] p-6">

                  <h2 className="font-bold">
                    Matched Skills
                  </h2>

                  <div className="mt-4 flex flex-wrap gap-2">

                    {dashboard.matchedSkills.map(
                      (skill) => (
                        <span
                          key={skill}
                          className="rounded-lg bg-emerald-500/20 px-3 py-1 text-sm"
                        >
                          {skill}
                        </span>
                      )
                    )}

                  </div>

                  <h2 className="mt-6 font-bold">
                    Missing Skills
                  </h2>

                  <div className="mt-4 flex flex-wrap gap-2">

                    {dashboard.missingSkills.map(
                      (skill) => (
                        <span
                          key={skill}
                          className="rounded-lg bg-rose-500/20 px-3 py-1 text-sm"
                        >
                          {skill}
                        </span>
                      )
                    )}

                  </div>

                </div>

                <div className="grid gap-5 lg:grid-cols-3">

                  <div className="rounded-xl border border-emerald-300/20 bg-emerald-300/10 p-5">

                    <h2 className="font-bold text-emerald-100">
                      Resume Strengths
                    </h2>

                    <div className="mt-4 space-y-3">

                      {dashboard.strengths.map(
                        (item) => (
                          <div
                            key={item}
                            className="rounded-lg bg-emerald-500/10 p-3 text-sm"
                          >
                            {item}
                          </div>
                        )
                      )}

                    </div>

                  </div>

                  <div className="rounded-xl border border-rose-300/20 bg-rose-300/10 p-5">

                    <h2 className="font-bold text-rose-100">
                      Resume Weaknesses
                    </h2>

                    <div className="mt-4 space-y-3">

                      {dashboard.weaknesses.map(
                        (item) => (
                          <div
                            key={item}
                            className="rounded-lg bg-rose-500/10 p-3 text-sm"
                          >
                            {item}
                          </div>
                        )
                      )}

                    </div>

                  </div>

                  <div className="rounded-xl border border-cyan-300/20 bg-cyan-300/10 p-5">

                    <h2 className="font-bold text-cyan-100">
                      Resume Recommendations
                    </h2>

                    <div className="mt-4 space-y-3">

                      {dashboard.recommendations.map(
                        (item) => (
                          <div
                            key={item}
                            className="rounded-lg bg-cyan-500/10 p-3 text-sm"
                          >
                            {item}
                          </div>
                        )
                      )}

                    </div>

                  </div>

                </div>

              </div>
            )}

            {activeTab ===
              "Cover Letter" && (
              <div className="rounded-xl border border-white/10 bg-white/[0.08] p-6">

                <button
                  onClick={
                    handleGenerateCoverLetter
                  }
                  disabled={
                    coverLetterLoading
                  }
                  className="w-full rounded-xl bg-cyan-300 py-3 font-bold text-slate-950"
                >
                  {coverLetterLoading
                    ? "Generating..."
                    : "Generate Cover Letter"}
                </button>

                {coverLetterResult?.status ===
                  "success" && (
                  <div className="mt-5 whitespace-pre-line rounded-xl border border-cyan-300/20 bg-slate-950/50 p-5 leading-7">
                    {
                      coverLetterResult.text
                    }
                  </div>
                )}

              </div>
            )}

            {activeTab ===
              "Bullet Rewriter" && (
              <div className="rounded-xl border border-white/10 bg-white/[0.08] p-6">

                <textarea
                  value={bulletText}
                  onChange={(e) =>
                    setBulletText(
                      e.target.value
                    )
                  }
                  placeholder="Paste resume bullet..."
                  className="min-h-40 w-full rounded-xl border border-white/10 bg-slate-950/55 p-4 outline-none"
                />

                <button
                  onClick={
                    handleRewriteBullet
                  }
                  disabled={bulletLoading}
                  className="mt-5 w-full rounded-xl bg-cyan-300 py-3 font-bold text-slate-950"
                >
                  {bulletLoading
                    ? "Rewriting..."
                    : "Rewrite Bullet"}
                </button>

                {bulletResult?.status ===
                  "success" && (
                  <div className="mt-5 rounded-xl border border-cyan-300/20 bg-slate-950/50 p-5">

                    <p className="font-bold">
                      Rewritten Bullet
                    </p>

                    <p className="mt-3 leading-7">
                      {
                        bulletResult.rewritten
                      }
                    </p>

                  </div>
                )}

              </div>
            )}

          </div>

        </div>

      </div>

    </main>
  );
};

export default Home;