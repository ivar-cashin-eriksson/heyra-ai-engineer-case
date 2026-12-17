/** The week plan as `POST /api/plan` returns it (see fixtures/weeks/). */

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
}

export interface Dish {
  track: Track
  name: string
  description: string
  ingredients: Ingredient[]
  portion_grams: number
  cost_eur: number
  kcal: number
  allergens: Allergen[]
}

export interface Day {
  day: string
  meat: Dish
  veggie: Dish
}

export interface WeekPlan {
  week_of: string
  generated_at: string
  source: string
  /** Optional remark about the week as a whole, shown above the table. */
  note?: string | null
  days: Day[]
}

export const ALLERGENS: Allergen[] = ['gluten', 'nuts', 'dairy']

export async function generatePlan(): Promise<WeekPlan> {
  const res = await fetch('/api/plan', { method: 'POST' })
  if (!res.ok) {
    const detail = await res.text().catch(() => '')
    throw new Error(`The planner answered ${res.status}${detail ? `: ${detail.slice(0, 200)}` : ''}`)
  }
  return res.json()
}
