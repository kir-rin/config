#!/usr/bin/env node
import fs from 'node:fs'

const [mode, endpoint, out, ...targets] = process.argv.slice(2)
if (!['search', 'post'].includes(mode) || !/^wss?:\/\//.test(endpoint ?? '') || !out || !targets.length) {
  console.error('사용법: x-read.mjs <search|post> <ws://...> <결과.json> <검색어 또는 글 주소>...')
  process.exit(2)
}
const bad = mode === 'post' && targets.find((t) => !/^https:\/\/x\.com\/\w+\/status\/\d+/.test(t))
if (bad) {
  console.error(`X 글 주소가 아니에요: ${bad}`)
  process.exit(2)
}

const sleep = (ms) => new Promise((ok) => setTimeout(ok, ms))
const ws = new WebSocket(endpoint)
const waiting = new Map()
let id = 0
await new Promise((ok, no) => {
  const late = setTimeout(() => no(new Error('20초 안에 연결되지 않았어요. 브라우저의 허용 창을 확인해 주세요.')), 20000)
  ws.onopen = () => { clearTimeout(late); ok() }
  ws.onerror = () => { clearTimeout(late); no(new Error('브라우저에 연결하지 못했어요.')) }
}).catch((e) => { console.error(e.message); process.exit(1) })
ws.onmessage = (e) => {
  const m = JSON.parse(e.data)
  waiting.get(m.id)?.(m)
  waiting.delete(m.id)
}
const send = (method, params = {}, sessionId) => new Promise((ok, no) => {
  const n = ++id
  const late = setTimeout(() => { waiting.delete(n); no(new Error(`${method} 응답 없음`)) }, 20000)
  waiting.set(n, (m) => { clearTimeout(late); m.error ? no(new Error(m.error.message)) : ok(m.result) })
  ws.send(JSON.stringify({ id: n, method, params, sessionId }))
})

const ITEMS = `[...document.querySelectorAll('main ul>li, main article')]`
const READ = `(() => ${ITEMS}.map((a) => {
  const path = a.querySelector('a[href*="/status/"]')?.getAttribute('href')?.match(/^\\/[^/]+\\/status\\/\\d+/)?.[0]
  const likes = [...a.querySelectorAll('[aria-label]')].map((b) => b.getAttribute('aria-label')).find((x) => /\\d[\\d,.]*[KM]? Likes?|마음에 들어요/.test(x))
  const media = [...a.querySelectorAll('img,video')].map((i) => i.tagName === 'IMG' ? i.src : i.poster).filter((x) => /media|video_thumb/.test(x ?? '')).slice(0, 4)
  const links = [...a.querySelectorAll('a[href*="t.co/"]')].map((l) => l.innerText + ' ' + l.href).slice(0, 5)
  return { url: path && 'https://x.com' + path, likes, text: a.innerText.slice(0, 4000), links, media, ad: /\\nAd\\n|\\bAd from /.test(a.innerText) }
}).filter((t) => t.url && !t.ad))()`

let targetId
const finish = async (code) => {
  if (targetId) await send('Target.closeTarget', { targetId }).catch(() => {})
  ws.close()
  process.exit(code)
}
process.on('SIGINT', () => finish(130))
process.on('SIGTERM', () => finish(143))

const all = {}
let failed = 0
try {
  targetId = (await send('Target.createTarget', { url: 'about:blank', background: true })).targetId
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true })
  const run = async (expression) => (await send('Runtime.evaluate', { expression, returnByValue: true }, sessionId)).result?.value
  await send('Emulation.setFocusEmulationEnabled', { enabled: true }, sessionId)
  for (const t of targets) {
    try {
      await send('Page.navigate', { url: mode === 'post' ? t : `https://x.com/search?q=${encodeURIComponent(t)}&src=typed_query` }, sessionId)
      await sleep(4000)
      for (let i = 0; i < 12 && !(await run(`${ITEMS}.length || /No results for|검색 결과가 없습니다/.test(document.querySelector('main')?.innerText ?? '')`)); i++) await sleep(1000)
      const got = new Map()
      const main = mode === 'post' ? await run(`document.querySelector('main')?.innerText.slice(0, 8000)`) : undefined
      for (let i = 0; i < 3; i++) {
        for (const p of (await run(READ)) ?? []) got.set(p.url, p)
        await run('scrollBy(0, 1800)')
        await sleep(1500)
      }
      all[t] = { posts: [...got.values()], ...(main && { main }) }
      console.log(`${t}: ${got.size}개`)
      for (const p of got.values()) console.log(`  ${p.likes ?? '하트 모름'} ${p.url} ${p.text.replace(/\s+/g, ' ').slice(0, 140)}`)
    } catch (e) {
      failed++
      all[t] = { error: e.message }
      console.error(`${t}: ${e.message}`)
    }
    fs.writeFileSync(out, JSON.stringify(all, null, 1))
  }
} catch (e) {
  failed++
  console.error(e.message)
}
await finish(failed ? 1 : 0)
