import creatorVoiceLogo from '../assets/creatorvoice-logo.svg'

const improvementIcon = 'M4 20l4-1 11-11-3-3L5 16l-1 4Zm10-13 3 3M5 4v4M3 6h4'

const features = [
  {
    title: 'Script Analysis',
    description: 'See where your draft works well and where it could be clearer or more engaging.',
    icon: 'M4 19h16M7 15v-4m5 4V6m5 9V9',
  },
  {
    title: 'AI Improvement',
    description: 'Get a refined draft that preserves your message, tone, and creative intent.',
    icon: improvementIcon,
  },
  {
    title: 'Alternative Hooks',
    description: 'Explore three different openings for your short-form video.',
    icon: 'M3 12h7m0 0 4-6h6m-10 6h10m-10 0 4 6h6',
  },
  {
    title: 'Factual Review',
    description: 'Spot potentially unsupported claims by comparing the draft with your source script.',
    icon: 'M12 22s7-3 7-10V5l-7-3-7 3v7c0 7 7 10 7 10Zm-3-10 2 2 4-4',
  },
]

const steps = [
  {
    title: 'Add your script',
    description: "Paste your original video script into Creator Studio. It doesn't have to be perfect.",
    icon: 'M6 3h9l4 4v14H6zM14 3v5h5M9 12h7m-7 4h5',
  },
  {
    title: 'Customize your content',
    description: 'Choose your target audience, tone, platform, and video duration.',
    icon: 'M4 6h6m4 0h6M4 12h11m4 0h1M4 18h2m4 0h10M10 4v4m5 2v4M6 16v4',
  },
  {
    title: 'Analyze & improve',
    description: 'Let AI refine your script and generate three alternative hooks while preserving your unique voice.',
    icon: improvementIcon,
  },
  {
    title: 'Review & create',
    description: 'Choose your favorite hook, review the suggestions, and personalize your script before filming.',
    icon: 'M4 6h12v12H4zM16 10l4-3v10l-4-3M7 12l2 2 4-4',
  },
]

const technologies = ['Python', 'LangChain', 'LangGraph', 'Pydantic', 'Groq', 'FastAPI', 'React']

function HomeIcon({ path }) {
  return (
    <span className="feature-icon" aria-hidden="true">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round">
        <path d={path} />
      </svg>
    </span>
  )
}

function Home() {
  return (
    <div className="home-page">
      <section className="home-hero" aria-labelledby="home-title">
        <div className="hero-copy">
          <p className="hero-label">AI-powered script assistant</p>
          <h1 id="home-title">Better scripts.<br /><span>Stronger content.</span></h1>
          <p className="hero-description">Refine your ideas, improve your scripts, and keep your unique voice.</p>
          <a className="primary-link" href="#/studio">
            Try Creator Studio <span aria-hidden="true">→</span>
          </a>
          <ul className="platform-list" aria-label="Supported platforms">
            <li>TikTok</li>
            <li>Instagram Reels</li>
            <li>YouTube Shorts</li>
          </ul>
        </div>
        <div className="hero-art">
          <img className="hero-logo" src={creatorVoiceLogo} alt="" width={720} height={600} />
        </div>
      </section>

      <section className="home-section" aria-labelledby="features-title">
        <h2 id="features-title">Core features</h2>
        <ul className="feature-grid">
          {features.map(({ title, description, icon }) => (
            <li className="feature-card" key={title}>
              <HomeIcon path={icon} />
              <h3>{title}</h3>
              <p>{description}</p>
            </li>
          ))}
        </ul>
      </section>

      <section className="home-section" aria-labelledby="workflow-title">
        <h2 id="workflow-title">How it works</h2>
        <p className="workflow-subtitle">From your first draft to a better script in four simple steps.</p>
        <ol className="workflow-list" role="list">
          {steps.map(({ title, description, icon }, index) => (
            <li key={title}>
              <div className="step-marker">
                <HomeIcon path={icon} />
                <span className="step-number" aria-hidden="true">{String(index + 1).padStart(2, '0')}</span>
              </div>
              <h3>{title}</h3>
              <p>{description}</p>
            </li>
          ))}
        </ol>
        <p className="workflow-tip">
          <strong>Creator tip</strong> Be specific about your target audience and desired tone. The more context you provide, the more personalized your results can be.
        </p>
      </section>

      <div className="project-details">
        <section aria-labelledby="technology-title">
          <h2 id="technology-title">Technology stack</h2>
          <ul className="technology-list">
            {technologies.map((technology) => <li key={technology}>{technology}</li>)}
          </ul>
          <p>Configured LLM <strong>GPT-OSS 20B</strong></p>
          <p>CreatorVoice AI uses two specialized AI agents that work together through LangGraph to analyze and improve scripts. Pydantic validates structured responses, while a final evaluation reviews script quality and identifies potentially unsupported claims.</p>
        </section>
        <section aria-labelledby="about-title">
          <h2 id="about-title">About the project</h2>
          <p>CreatorVoice AI is a college project I developed as part of my Software Development degree to explore how artificial intelligence can help content creators. My goal was to build a practical application that helps users improve their scripts while keeping their original ideas and personal style.</p>
          <p>Through this project, I was able to apply my skills in full-stack development, LLM integration, workflow design, API development, testing, and cloud deployment.</p>
          <dl className="project-credits">
            <dt>Developer</dt><dd>Jenniffer Montoya</dd>
            <dt>Course</dt><dd>ITAI-4350 — Projects in Machine Learning</dd>
            <dt>College</dt><dd>Dallas College</dd>
          </dl>
        </section>
      </div>
    </div>
  )
}

export default Home
