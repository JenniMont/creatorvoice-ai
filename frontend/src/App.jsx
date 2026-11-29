import { useEffect, useRef, useState } from 'react'
import creatorVoiceLogo from './assets/creatorvoice-logo.svg'
import CreatorStudio from './pages/CreatorStudio.jsx'
import Home from './pages/Home.jsx'
import './App.css'

function currentPage() {
  return window.location.hash === '#/studio' ? 'studio' : 'home'
}

function App() {
  const [page, setPage] = useState(currentPage)
  const previousPage = useRef(page)
  const main = useRef(null)
  const isStudio = page === 'studio'

  useEffect(() => {
    function updatePage() {
      setPage(currentPage())
    }

    window.addEventListener('hashchange', updatePage)
    return () => window.removeEventListener('hashchange', updatePage)
  }, [])

  useEffect(() => {
    document.title = isStudio ? 'Creator Studio | CreatorVoice AI' : 'CreatorVoice AI'
    if (previousPage.current !== page) {
      previousPage.current = page
      window.scrollTo(0, 0)
      main.current.focus({ preventScroll: true })
    }
  }, [isStudio, page])

  return (
    <div className="app">
      <header className="site-header">
        <div className="container header-inner">
          <a className="brand" href="#/" aria-label="CreatorVoice AI home">
            <img className="brand-icon" src={creatorVoiceLogo} alt="" />
            CreatorVoice AI
          </a>
          <nav className="site-nav" aria-label="Main navigation">
            <a href="#/" aria-current={!isStudio ? 'page' : undefined}>Home</a>
            <a href="#/studio" aria-current={isStudio ? 'page' : undefined}>Creator Studio</a>
          </nav>
        </div>
      </header>

      <main className="container page-content" ref={main} tabIndex={-1}>
        {isStudio ? <CreatorStudio /> : <Home />}
      </main>

      <footer className="site-footer">
        <div className="container footer-inner">
          <strong>CreatorVoice AI</strong>
          <p>
            Your ideas + Our creativity = Endless{' '}
            <span className="footer-tagline-end">
              possibilities{' '}
              <svg width="14" height="14" viewBox="0 0 16 16" fill="var(--color-lavender)" aria-hidden="true">
                <path d="M8 0c.9 5.1 2.9 7.1 8 8-5.1.9-7.1 2.9-8 8C7.1 10.9 5.1 8.9 0 8 5.1 7.1 7.1 5.1 8 0Z" />
              </svg>
            </span>
          </p>
        </div>
      </footer>
    </div>
  )
}

export default App
