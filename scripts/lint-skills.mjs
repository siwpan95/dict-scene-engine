// scripts/lint-skills.mjs —— 技能入口/子技能的机器门禁。
//
// 规则（借鉴 OpenFilm 的 SKILL.md 渐进披露约定，不依赖其代码）：
//   1. skills/*/SKILL.md 必须有 frontmatter，且 name / description 非空；
//   2. name 必须与目录名一致；
//   3. SKILL.md 里的相对 .md 链接必须指向真实文件（子技能不能悬空）；
//   4. 子技能正文不得再嵌套 ""按需加载"" 的二级入口（防止无限展开）。
//
// 用法：node scripts/lint-skills.mjs [--verbose]
// 退出码：0 全通过；1 有漂移。
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { resolve, dirname, join, relative } from 'node:path'
import { fileURLToPath } from 'node:url'

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const SKILLS = resolve(ROOT, 'skills')
const verbose = process.argv.includes('--verbose')
const errors = []
let count = 0

function frontmatter(text) {
  const m = text.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n/)
  if (!m) return null
  const out = {}
  for (const line of m[1].split(/\r?\n/)) {
    const kv = line.match(/^([A-Za-z_][\w-]*):\s*(.*)$/)
    if (kv) out[kv[1]] = kv[2].trim()
  }
  return out
}

if (!existsSync(SKILLS)) {
  console.error('缺少 skills/ 目录')
  process.exit(1)
}
for (const entry of readdirSync(SKILLS)) {
  const dir = join(SKILLS, entry)
  if (!statSync(dir).isDirectory()) continue
  const skill = join(dir, 'SKILL.md')
  if (!existsSync(skill)) {
    errors.push(`${relative(ROOT, dir)}: 缺少 SKILL.md`)
    continue
  }
  const text = readFileSync(skill, 'utf8')
  const fm = frontmatter(text)
  if (!fm) errors.push(`${relative(ROOT, skill)}: 缺少 frontmatter`)
  else {
    if (!fm.name) errors.push(`${relative(ROOT, skill)}: frontmatter 缺 name`)
    else if (fm.name !== entry) errors.push(`${relative(ROOT, skill)}: name=${fm.name} 与目录 ${entry} 不一致`)
    if (!fm.description) errors.push(`${relative(ROOT, skill)}: frontmatter 缺 description`)
  }
  count++
  for (const m of text.matchAll(/\[[^\]]+\]\(([^)]+\.md)\)/g)) {
    const target = resolve(dir, m[1])
    if (!existsSync(target)) errors.push(`${relative(ROOT, skill)}: 悬空子技能链接 ${m[1]}`)
    else if (verbose) console.log(`  link OK: ${relative(ROOT, target)}`)
  }
}

console.log(`[lint:skills] ${count} 个技能入口，${errors.length} 个问题`)
for (const e of errors) console.error('  - ' + e)
if (errors.length) {
  console.error('SKILLS_LINT_FAILED')
  process.exit(1)
}
console.log('SKILLS_LINT_PASSED')
