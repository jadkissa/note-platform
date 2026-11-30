import { useEffect, useState } from 'react'

export default function App() {
  const [notes, setNotes] = useState([])
  const [text, setText] = useState('')

  async function loadNotes() {
    const response = await fetch('/notes')
    setNotes(await response.json())
  }

  useEffect(() => {
    loadNotes()
  }, [])

  async function onSubmit(event) {
    event.preventDefault()
    await fetch('/notes', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text }),
    })
    setText('')
    loadNotes()
  }

  return (
    <main>
      <h1>Notes</h1>
      <form onSubmit={onSubmit}>
        <input
          value={text}
          onChange={(event) => setText(event.target.value)}
        />
        <button type="submit">Add</button>
      </form>
      <ul>
        {notes.map((note) => (
          <li key={note.id}>{note.text}</li>
        ))}
      </ul>
    </main>
  )
}