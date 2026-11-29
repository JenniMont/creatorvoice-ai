import { useState } from 'react'

const tones = [
  'Friendly', 'Professional', 'Educational', 'Persuasive',
  'Funny and playful', 'Inspirational', 'Casual', 'Custom',
]
const platforms = ['TikTok', 'Instagram Reels', 'YouTube Shorts']
const durations = [15, 30, 45, 60, 90, 120, 180]

const initialValues = {
  original_script: '',
  target_audience: '',
  tone: 'Friendly',
  customTone: '',
  platform: 'TikTok',
  video_length: '30',
}

const exampleValues = {
  ...initialValues,
  original_script: 'Hi everyone. Today I want to talk about three tips for creating better videos. First, use good lighting. Second, make sure your audio is clear. Third, post consistently. Thanks for watching.',
  target_audience: 'Beginner content creators.',
}

function ScriptForm({ onSubmit, onClear, isLoading = false }) {
  const [values, setValues] = useState(initialValues)
  const [errors, setErrors] = useState({})
  const originalScript = values.original_script.trim()
  const characterCount = Array.from(originalScript).length
  const isCustomTone = values.tone === 'Custom'

  function handleChange(event) {
    const { name, value } = event.target
    setValues((current) => ({ ...current, [name]: value }))
    setErrors((current) => ({
      ...current,
      [name]: undefined,
      ...(name === 'tone' ? { customTone: undefined } : {}),
    }))
  }

  function resetForm(newValues) {
    if (isLoading) return
    setValues(newValues)
    setErrors({})
    onClear?.()
  }

  function handleSubmit(event) {
    event.preventDefault()
    if (isLoading) return

    const payload = {
      original_script: originalScript,
      target_audience: values.target_audience.trim(),
      tone: (isCustomTone ? values.customTone : values.tone).trim(),
      platform: values.platform.trim(),
      video_length: Number(values.video_length),
    }

    const nextErrors = {}
    if (characterCount < 10 || characterCount > 10000) {
      nextErrors.original_script = 'Enter a script between 10 and 10,000 characters.'
    }
    if (!payload.target_audience) {
      nextErrors.target_audience = 'Enter a target audience.'
    }
    if (!payload.tone) {
      nextErrors[isCustomTone ? 'customTone' : 'tone'] = isCustomTone
        ? 'Enter a custom tone.'
        : 'Choose a tone.'
    }
    if (!platforms.includes(payload.platform)) {
      nextErrors.platform = 'Choose a platform.'
    }
    if (!durations.includes(payload.video_length)) {
      nextErrors.video_length = 'Choose a video duration.'
    }

    setErrors(nextErrors)
    const firstInvalidField = Object.keys(nextErrors)[0]
    if (firstInvalidField) {
      event.currentTarget.elements.namedItem(firstInvalidField)?.focus()
      return
    }

    onSubmit(payload)
  }

  function validationProps(name, hintId) {
    return {
      'aria-invalid': Boolean(errors[name]),
      'aria-describedby': [hintId, errors[name] && `studio-${name}-error`]
        .filter(Boolean).join(' ') || undefined,
    }
  }

  function fieldError(name) {
    return errors[name] && (
      <p className="studio-field-error" id={`studio-${name}-error`} role="alert">
        {errors[name]}
      </p>
    )
  }

  return (
    <form className="studio-card script-form" aria-labelledby="script-form-title" onSubmit={handleSubmit} noValidate>
      <h2 id="script-form-title">Script details</h2>
      <div className="studio-field">
        <label htmlFor="studio-script">Original script</label>
        <textarea
          id="studio-script"
          name="original_script"
          rows={8}
          value={values.original_script}
          onChange={handleChange}
          required
          {...validationProps('original_script', 'studio-script-count')}
        />
        <p className="studio-character-count" id="studio-script-count">
          {characterCount.toLocaleString('en-US')} / 10,000 characters
        </p>
        {fieldError('original_script')}
      </div>

      <div className="studio-field">
        <label htmlFor="studio-audience">Target audience</label>
        <input
          id="studio-audience"
          name="target_audience"
          value={values.target_audience}
          onChange={handleChange}
          required
          {...validationProps('target_audience')}
        />
        {fieldError('target_audience')}
      </div>

      <div className="studio-field">
        <label htmlFor="studio-tone">Tone</label>
        <select
          id="studio-tone"
          name="tone"
          value={values.tone}
          onChange={handleChange}
          required
          {...validationProps('tone')}
        >
          {tones.map((tone) => <option key={tone}>{tone}</option>)}
        </select>
        {fieldError('tone')}
      </div>

      {isCustomTone && (
        <div className="studio-field">
          <label htmlFor="studio-custom-tone">Custom tone</label>
          <input
            id="studio-custom-tone"
            name="customTone"
            value={values.customTone}
            onChange={handleChange}
            required
            {...validationProps('customTone')}
          />
          {fieldError('customTone')}
        </div>
      )}

      <div className="studio-field-row">
        <div className="studio-field">
          <label htmlFor="studio-platform">Platform</label>
          <select
            id="studio-platform"
            name="platform"
            value={values.platform}
            onChange={handleChange}
            required
            {...validationProps('platform')}
          >
            {platforms.map((platform) => <option key={platform}>{platform}</option>)}
          </select>
          {fieldError('platform')}
        </div>

        <div className="studio-field">
          <label htmlFor="studio-duration">Video duration</label>
          <select
            id="studio-duration"
            name="video_length"
            value={values.video_length}
            onChange={handleChange}
            required
            {...validationProps('video_length')}
          >
            {durations.map((duration) => <option key={duration} value={duration}>{duration} seconds</option>)}
          </select>
          {fieldError('video_length')}
        </div>
      </div>

      <div className="studio-actions">
        <button className="studio-submit" type="submit" disabled={isLoading}>Analyze &amp; Improve</button>
        <button className="studio-secondary" type="button" disabled={isLoading} onClick={() => resetForm(exampleValues)}>Load Example</button>
        <button className="studio-secondary" type="button" disabled={isLoading} onClick={() => resetForm(initialValues)}>Clear</button>
      </div>
    </form>
  )
}

export default ScriptForm
