import assert from 'node:assert/strict'
import { test } from 'node:test'
import { parse, pwOk, soundsUrgent, splitAnswer } from '../src/lib/text.ts'

test('answers split into advice and the warning part', () => {
  const src = '**Ask a pharmacist.** Rest.\n\n**Get help sooner if**\n- it lasts a week\n- you feel worse\n\n⚕️ Not medical advice.'
  const { advice, net } = splitAnswer(src, 'Ask a pharmacist')
  assert.equal(advice, 'Rest.')
  const blocks = parse(net)
  assert.deepEqual(blocks.map((b) => [b.list, b.rows.length]), [[false, 1], [true, 2]])
  assert.equal(blocks[0].rows[0][0].bold, true)
})

test('answer text can never become HTML or an unsafe link', () => {
  const [b] = parse('<img src=x onerror=alert(1)> [x](javascript:alert(1)) [ok](https://www.nhs.uk/)')
  assert.deepEqual(b.rows[0].map((s) => s.href).filter(Boolean), ['https://www.nhs.uk/'])
  assert.ok(b.rows[0][0].text.includes('<img'))
})

test('emergency words are spotted before any sign-in', () => {
  for (const t of ['Chest pain spreading to my arm', 'I can’t breathe', 'my baby is floppy', 'I want to die']) assert.ok(soundsUrgent(t), t)
  for (const t of ['Runny nose and sneezing', 'sore knee for a week']) assert.ok(!soundsUrgent(t), t)
})

test('password rules match the server', () => {
  assert.ok(pwOk('Abcdef1!'))
  for (const p of ['abcdef1!', 'Abcdefg!', 'Abcdefg1', 'Ab1!', 'A1!' + 'a'.repeat(70)]) assert.ok(!pwOk(p), p)
})
