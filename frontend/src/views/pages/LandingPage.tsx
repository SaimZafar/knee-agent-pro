import { Link } from "react-router-dom";
import { useAuth } from "../../controllers/auth";
import SampleEvidence from "../components/SampleEvidence";
import Splash from "../components/Splash";

export default function LandingPage() {
  const { user } = useAuth();
  return (
    <div className="landing">
      <Splash />
      <header className="topbar">
        <Link to="/" className="brand">Knee MRI Evidence Agent</Link>
        <div className="spacer" />
        {user ? (
          <Link className="button cta" to="/dashboard">Open dashboard</Link>
        ) : (
          <>
            <Link className="link" to="/login">Sign in</Link>
            <Link className="button cta" to="/login?mode=register">Create account</Link>
          </>
        )}
      </header>
      <div className="banner">Research prototype. Not a medical device. Not for diagnosis or treatment decisions.</div>

      <section className="land-hero">
        <div className="land-hero-text">
          <h1>See why the model scored a knee MRI the way it did</h1>
          <p className="land-lead">Upload a knee MRI exam and get probabilities for abnormal findings, ACL tear and meniscal tear, together with the slices that pushed each score up or down.</p>
          <div className="row wrap">
            {user ? (
              <Link className="button primary" to="/dashboard">Open dashboard</Link>
            ) : (
              <>
                <Link className="button primary" to="/login?mode=register">Create account</Link>
                <Link className="button" to="/login">Sign in</Link>
              </>
            )}
          </div>
          {!user && <p className="small muted">Just looking? <Link to="/login?demo=1">Open the demo account</Link>, which comes with a synthetic sample exam.</p>}
        </div>
        <SampleEvidence />
      </section>

      <section className="land-section">
        <h2>How it works</h2>
        <ol className="land-steps">
          <li>
            <h3>Upload</h3>
            <p>Add the three MRNet volumes (sagittal, coronal and axial as <code>.npy</code> files), or create a synthetic sample exam to try the app without any data.</p>
          </li>
          <li>
            <h3>Analyze</h3>
            <p>Run a fast analysis (8 slices per plane) or a full one (16). It runs in the background and the page updates when it finishes.</p>
          </li>
          <li>
            <h3>Review</h3>
            <p>Check the probabilities, open the slices that drove each score, read the report, ask questions about the exam and download a PDF.</p>
          </li>
        </ol>
      </section>

      <section className="land-section">
        <h2>What you get</h2>
        <dl className="land-features">
          <div><dt>Evidence, not only a score</dt><dd>Every sampled slice shows how much it contributed to each score. Click one to open it in the viewer.</dd></div>
          <div><dt>Open about uncertainty</dt><dd>Borderline results are flagged as uncertain. Threshold calls appear only in full mode, where the thresholds were tuned.</dd></div>
          <div><dt>Reports that check their numbers</dt><dd>With an LLM connected, every percentage in the report must match a number the tools returned. If one does not, the report falls back to a template.</dd></div>
          <div><dt>Works without an LLM</dt><dd>With no key set, you still get the real model predictions, a template report and chat answers built from the stored results.</dd></div>
          <div><dt>A chat for each exam</dt><dd>Ask which slices drove a score or how uncertain a result is. The conversation is saved with the exam.</dd></div>
          <div><dt>Private to your account</dt><dd>Exams, analyses and chats belong to the account that created them. You can download reports as PDF or Markdown.</dd></div>
        </dl>
      </section>

      <section className="land-section land-limits">
        <h2>What to keep in mind</h2>
        <p>Evaluated out of fold on 1,130 MRNet exams, the pipeline scored an AUC of 0.911 for abnormal, 0.921 for ACL tear and 0.837 for meniscal tear. That is a research result from single-centre data with no external validation.</p>
        <p>Slice contributions describe the model&apos;s score, not anatomy. Uploaded exams are stored unencrypted on the server&apos;s disk, so use only anonymised data. A qualified radiologist must review any real exam.</p>
      </section>

      {!user && (
        <section className="land-cta">
          <h2>Try it on a sample exam</h2>
          <div className="row wrap">
            <Link className="button cta" to="/login?mode=register">Create account</Link>
            <Link className="button ghost" to="/login">Sign in</Link>
          </div>
        </section>
      )}
    </div>
  );
}