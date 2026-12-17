/**
 * The week plan as `POST /api/plan` returns it. The models are in engine/plan.py.
 * Fields marked optional are missing from the old sample weeks in fixtures/weeks/.
 */

export type Track = 'meat' | 'veggie'
export type Allergen = 'gluten' | 'nuts' | 'dairy'
export type Role = 'carb' | 'protein' | 'vegetable' | 'sauce' | 'other'

export interface Ingredient {
  product_id: number
  product_name: string
  ingredient_group: string
  dietary_class: 'vegan' | 'vegetarian' | 'meat'
  role: Role
  grams: number
  cost_eur: number
  kcal: number
  allergens: Allergen[]
  /** What the recipe calls it; null for a side the planner added. */
  recipe_ingredient?: string | null
  match?: 'match' | 'substitute' | 'side'
}

export interface Dish {
  recipe_id?: number
  track: Track
  name: string
  description: string
  /** A path on the API, such as /images/53053.jpg. */
  image?: string
  category?: string
  area?: string | null
  source_url?: string
  ingredients: Ingredient[]
  portion_grams: number
  cost_eur: number
  kcal: number
  allergens: Allergen[]
  /** Recipe ingredients the catalogue can't supply, such as wine. */
  not_in_catalogue?: string[]
}

export interface Day {
  day: string
  meat: Dish
  veggie: Dish
}

export interface WishProblem {
  day: string
  track: Track | 'both'
  explanation: string
}

/** One of the canteen's wishes. No problems means Claude found it met. */
export interface WishCheck {
  wish: string
  problems: WishProblem[]
}

export interface WeekPlan {
  week_of: string
  generated_at: string
  source: string
  /** Optional remark about the week as a whole, shown above the table. */
  note?: string | null
  /** Missing when nothing was checked: random weeks, or no wishes. */
  wish_checks?: WishCheck[] | null
  days: Day[]
}

export const ALLERGENS: Allergen[] = ['gluten', 'nuts', 'dairy']

/** Where a photo path from the API is served from, through the dev server's proxy. */
export const imageUrl = (path: string) => `/api${path}`

/**
 * Why a plan didn't come back. `planner`: the engine refused, with a message for
 * the user. `server`: the API failed or isn't running.
 */
export class PlanFailure extends Error {
  readonly kind: 'planner' | 'server'
  constructor(kind: 'planner' | 'server', message: string) {
    super(message)
    this.kind = kind
  }
}

export const MAX_WISHES = 500

/** With `useLlm`, Claude picks the recipes, which costs money. Otherwise they are random. */
export async function generatePlan(useLlm: boolean, wishes: string): Promise<WeekPlan> {
  let res: Response
  try {
    res = await fetch('/api/plan', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(useLlm ? { use_llm: true, wishes } : { use_llm: false }),
    })
  } catch {
    throw new PlanFailure('server', "Couldn't reach the planner.")
  }
  if (res.status === 422) {
    const body = await res.json().catch(() => null)
    const detail = typeof body?.detail === 'string' ? body.detail : 'The planner could not fill the week.'
    throw new PlanFailure('planner', detail)
  }
  if (!res.ok) {
    const text = await res.text().catch(() => '')
    throw new PlanFailure('server', `The planner answered ${res.status}${text ? `: ${text.slice(0, 200)}` : ''}`)
  }
  return res.json()
}

/** Saves the week as a printable page for the chef. */
export async function downloadSummary(plan: WeekPlan): Promise<void> {
  const res = await fetch('/api/summary', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(plan),
  })
  if (!res.ok) throw new Error(`The planner answered ${res.status}`)
  const url = URL.createObjectURL(await res.blob())
  const link = document.createElement('a')
  link.href = url
  link.download = `lunch-menu-${plan.week_of}.html`
  link.click()
  URL.revokeObjectURL(url)
}
