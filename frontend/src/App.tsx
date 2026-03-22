import { Routes, Route } from "react-router-dom";
import Layout from "./components/Layout";
import JobList from "./pages/JobList";
import AvatarSelect from "./pages/AvatarSelect";
import GenerationMode from "./pages/GenerationMode";
import PromptReview from "./pages/PromptReview";
import GeneratedAvatar from "./pages/GeneratedAvatar";
import UpscaledResult from "./pages/UpscaledResult";
import Animations from "./pages/Animations";
import FinalVideos from "./pages/FinalVideos";
import Download from "./pages/Download";

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<JobList />} />
        <Route path="/new" element={<AvatarSelect />} />
        <Route path="/job/:jobId/mode" element={<GenerationMode />} />
        <Route path="/job/:jobId/review" element={<PromptReview />} />
        <Route path="/job/:jobId/generated" element={<GeneratedAvatar />} />
        <Route path="/job/:jobId/upscaled" element={<UpscaledResult />} />
        <Route path="/job/:jobId/animations" element={<Animations />} />
        <Route path="/job/:jobId/videos" element={<FinalVideos />} />
        <Route path="/job/:jobId/download" element={<Download />} />
      </Routes>
    </Layout>
  );
}
