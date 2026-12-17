import { useState } from 'react'
import {
  CalendarDays,
  ChefHat,
  ChevronDown,
  CircleCheck,
  CircleHelp,
  Download,
  Drumstick,
  Euro,
  ExternalLink,
  Flame,
  Info,
  Layers,
  Leaf,
  Loader2,
  Milk,
  Nut,
  RotateCw,
  ShieldCheck,
  Shuffle,
  Sparkles,
  TriangleAlert,
  Wheat,
  type LucideIcon,
} from 'lucide-react'
import { toast } from 'sonner'

import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { Toaster } from '@/components/ui/sonner'
import { Switch } from '@/components/ui/switch'
import { Textarea } from '@/components/ui/textarea'
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip'
import {
  ALLERGENS,
  downloadSummary,
  generatePlan,
  imageUrl,
  MAX_WISHES,
  PlanFailure,
  type Allergen,
  type Conflict,
  type Dish,
  type Track,
  type WeekPlan,
  type WishCheck,
} from '@/lib/types'
import { cn } from '@/lib/utils'

const TRACKS: Record<Track, { label: string; icon: LucideIcon; tint: string }> = {
  meat: { label: 'Meat track', icon: Drumstick, tint: 'bg-rose-50 text-rose-700 ring-rose-200' },
  veggie: { label: 'Vegetarian track', icon: Leaf, tint: 'bg-emerald-50 text-emerald-700 ring-emerald-200' },
}

const ALLERGEN_ICONS: Record<Allergen, { icon: LucideIcon; label: string }> = {
  gluten: { icon: Wheat, label: 'Gluten' },
  nuts: { icon: Nut, label: 'Nuts' },
  dairy: { icon: Milk, label: 'Dairy' },
}


type State =
  | { kind: 'idle' }
  | { kind: 'loading'; useLlm: boolean }
  | { kind: 'ready'; plan: WeekPlan }
  | { kind: 'error'; message: string; failure: PlanFailure['kind']; useLlm: boolean }
  | { kind: 'conflict'; conflicts: Conflict[] }

export function App() {
  const [state, setState] = useState<State>({ kind: 'idle' })
  const [wishes, setWishes] = useState('')
  // Claude costs money, so it's off again on every page load.
  const [llmOn, setLlmOn] = useState(false)

  async function generate(useLlm: boolean, planAnyway = false) {
    setState({ kind: 'loading', useLlm })
    try {
      const plan = await generatePlan(useLlm, wishes, planAnyway)
      setState({ kind: 'ready', plan })
      toast.success('Week planned', { description: '10 mains across both tracks.' })
    } catch (e) {
      if (e instanceof PlanFailure && e.kind === 'conflict') {
        setState({ kind: 'conflict', conflicts: e.conflicts })
        return
      }
      const failure = e instanceof PlanFailure ? e.kind : 'server'
      const message = e instanceof Error ? e.message : String(e)
      setState({ kind: 'error', message, failure, useLlm })
    }
  }

  return (
    <TooltipProvider>
      <div className="min-h-svh">
        <header className="sticky top-0 z-40 border-b bg-background/80 backdrop-blur">
          <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-6">
            <div className="flex items-center gap-2 font-semibold tracking-tight">
              <span
                aria-hidden
                className="flex size-7 items-center justify-center rounded-lg bg-primary text-primary-foreground"
              >
                <ChefHat className="size-4" />
              </span>
              Canteen planner
              <span className="font-normal text-muted-foreground">weekly mains</span>
            </div>
          </div>
        </header>

        <main className="mx-auto max-w-6xl px-6 py-10">
          <div className="mb-6">
            <h1 className="text-2xl font-semibold tracking-tight">This week's mains</h1>
            <p className="mt-1 text-muted-foreground">
              Five days, two tracks. Every dish is built from products in the catalogue.
            </p>
          </div>

          <PlanControls
            wishes={wishes}
            onWishesChange={setWishes}
            llmOn={llmOn}
            onLlmChange={setLlmOn}
            loading={state.kind === 'loading' ? (state.useLlm ? 'llm' : 'random') : null}
            onGenerate={generate}
          />

          {state.kind === 'idle' && <EmptyState />}
          {state.kind === 'loading' && <PlanSkeleton />}
          {state.kind === 'conflict' && (
            <ConflictState conflicts={state.conflicts} onPlanAnyway={llmOn ? () => generate(true, true) : undefined} />
          )}
          {state.kind === 'error' && (
            <ErrorState
              message={state.message}
              failure={state.failure}
              // Never retry with Claude once it has been switched off.
              onRetry={!state.useLlm || llmOn ? () => generate(state.useLlm) : undefined}
            />
          )}
          {state.kind === 'ready' && (
            <>
              <PlanMeta plan={state.plan} />
              {state.plan.wish_checks && <WishChecks checks={state.plan.wish_checks} />}
              <PlanTable key={state.plan.generated_at} plan={state.plan} />
            </>
          )}
        </main>
        <Toaster position="bottom-right" richColors closeButton />
      </div>
    </TooltipProvider>
  )
}

function PlanControls({
  wishes,
  onWishesChange,
  llmOn,
  onLlmChange,
  loading,
  onGenerate,
}: {
  wishes: string
  onWishesChange: (wishes: string) => void
  llmOn: boolean
  onLlmChange: (on: boolean) => void
  loading: 'llm' | 'random' | null
  onGenerate: (useLlm: boolean) => void
}) {
  return (
    <section aria-label="Plan a week" className="mb-8 rounded-xl border bg-card p-4">
      <label htmlFor="wishes" className="text-sm font-medium">
        Wishes for the week
      </label>
      <Textarea
        id="wishes"
        className="mt-2"
        value={wishes}
        maxLength={MAX_WISHES}
        onChange={(e) => onWishesChange(e.target.value)}
        placeholder="For example: no pork, fish on Friday, something warming on Monday"
      />
      <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2 text-sm">
          <Switch id="use-llm" checked={llmOn} onCheckedChange={onLlmChange} disabled={loading !== null} />
          <label htmlFor="use-llm" className="cursor-pointer font-medium">
            Use Claude
          </label>
          <span className="text-muted-foreground">
            {llmOn ? 'Each click costs a little' : 'Off, so wishes are not used'}
          </span>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button size="lg" variant="outline" onClick={() => onGenerate(false)} disabled={loading !== null}>
            {loading === 'random' ? <Loader2 className="animate-spin" aria-hidden /> : <Shuffle aria-hidden />}
            Random recipes
          </Button>
          <Button size="lg" onClick={() => onGenerate(true)} disabled={!llmOn || loading !== null}>
            {loading === 'llm' ? <Loader2 className="animate-spin" aria-hidden /> : <Sparkles aria-hidden />}
            {loading === 'llm' ? 'Planning…' : 'Generate'}
          </Button>
        </div>
      </div>
    </section>
  )
}

function EmptyState() {
  return (
    <div className="flex flex-col items-center rounded-xl border border-dashed bg-card px-6 py-16 text-center">
      <span className="flex size-12 items-center justify-center rounded-full bg-accent text-accent-foreground">
        <CalendarDays className="size-6" aria-hidden />
      </span>
      <h2 className="mt-4 font-medium">No week planned yet</h2>
      <p className="mt-1 max-w-sm text-sm text-muted-foreground">
        Pick random recipes, or switch on Claude and generate, to get a meat and a vegetarian main for each weekday, with cost, calories
        and allergens per portion.
      </p>
    </div>
  )
}

function ConflictState({ conflicts, onPlanAnyway }: { conflicts: Conflict[]; onPlanAnyway?: () => void }) {
  return (
    <div role="alert" className="flex flex-wrap items-start gap-3 rounded-xl border border-amber-200 bg-amber-50 p-5">
      <TriangleAlert className="mt-0.5 size-5 shrink-0 text-amber-600" aria-hidden />
      <div className="min-w-60 flex-1">
        <h2 className="font-medium">No menu can meet all these wishes</h2>
        <ul className="mt-2 space-y-3 text-sm">
          {conflicts.map((c, n) => (
            <li key={n}>
              <p className="text-muted-foreground">{c.wishes.map((w) => `"${w}"`).join(' and ')}</p>
              <p className="mt-0.5">{c.question}</p>
            </li>
          ))}
        </ul>
        <p className="mt-3 text-sm text-muted-foreground">
          Change your wishes above and generate again. Nothing has been planned yet.
        </p>
      </div>
      {onPlanAnyway && (
        <Button variant="outline" onClick={onPlanAnyway}>
          <Sparkles aria-hidden />
          Plan anyway
        </Button>
      )}
    </div>
  )
}

function ErrorState({
  message,
  failure,
  onRetry,
}: {
  message: string
  failure: PlanFailure['kind']
  onRetry?: () => void
}) {
  return (
    <div role="alert" className="flex items-start gap-3 rounded-xl border border-destructive/30 bg-destructive/5 p-5">
      <TriangleAlert className="mt-0.5 size-5 shrink-0 text-destructive" aria-hidden />
      <div className="flex-1">
        <h2 className="font-medium">
          {failure === 'planner' ? "The planner couldn't fill the week" : "The week couldn't be planned"}
        </h2>
        <p className="mt-1 text-sm text-muted-foreground">{message}</p>
        {failure === 'server' && (
          <p className="mt-1 text-sm text-muted-foreground">
            Is the API running? Start it with{' '}
            <code className="rounded bg-muted px-1">uv run uvicorn webapp.api:app --port 8010</code>.
          </p>
        )}
      </div>
      {onRetry && (
        <Button variant="outline" onClick={onRetry}>
          <RotateCw aria-hidden />
          Try again
        </Button>
      )}
    </div>
  )
}

function PlanMeta({ plan }: { plan: WeekPlan }) {
  const weekOf = new Date(plan.week_of).toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric' })
  return (
    <div className="mb-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-muted-foreground">
      <span className="flex items-center gap-1.5">
        <CalendarDays className="size-4" aria-hidden />
        Week of {weekOf}
      </span>
      {plan.source === 'fixture' && (
        <span className="rounded-full bg-amber-50 px-2 py-0.5 text-xs font-medium text-amber-800 ring-1 ring-amber-200">
          Sample week (fixture)
        </span>
      )}
      {plan.source === 'random' && (
        <span className="rounded-full bg-sky-50 px-2 py-0.5 text-xs font-medium text-sky-800 ring-1 ring-sky-200">
          Random picks from the recipe library
        </span>
      )}
      {plan.source === 'llm' && (
        <span className="flex items-center gap-1 rounded-full bg-violet-50 px-2 py-0.5 text-xs font-medium text-violet-800 ring-1 ring-violet-200">
          <Sparkles className="size-3" aria-hidden />
          Picked by Claude from the recipe library
        </span>
      )}
      <DownloadButton plan={plan} />
      {plan.note && (
        <span className="flex basis-full items-center gap-1.5 text-foreground">
          <Layers className="size-4 text-primary" aria-hidden />
          {plan.note}
        </span>
      )}
    </div>
  )
}

function DownloadButton({ plan }: { plan: WeekPlan }) {
  async function download() {
    try {
      await downloadSummary(plan)
    } catch (e) {
      toast.error("The summary couldn't be downloaded", { description: e instanceof Error ? e.message : undefined })
    }
  }
  return (
    <Button variant="outline" className="ml-auto" onClick={download}>
      <Download aria-hidden />
      Download summary
    </Button>
  )
}

function wishStatus(check: WishCheck) {
  if (check.problems.length > 0)
    return { status: 'not met', icon: TriangleAlert, iconTint: 'text-amber-600', textTint: 'text-amber-800' }
  if (check.cannot_confirm)
    return { status: "can't confirm", icon: CircleHelp, iconTint: 'text-sky-600', textTint: 'text-sky-800' }
  return { status: 'met', icon: CircleCheck, iconTint: 'text-emerald-600', textTint: 'text-muted-foreground' }
}

function WishChecks({ checks }: { checks: WishCheck[] }) {
  return (
    <section aria-label="Wishes" className="mb-4 rounded-xl border bg-card p-4 text-sm">
      <h2 className="font-medium">
        Your wishes <span className="font-normal text-muted-foreground">· checked by Claude, so it can miss things</span>
      </h2>
      <ul className="mt-2 space-y-1.5">
        {checks.map((check, n) => {
          const { status, icon: Icon, iconTint, textTint } = wishStatus(check)
          return (
            <li key={n} className="flex items-start gap-2">
              <Icon className={cn('mt-0.5 size-4 shrink-0', iconTint)} aria-hidden />
              <div>
                {check.wish}
                <span className={textTint}> · {status}</span>
                {check.problems.map((p, i) => (
                  <p key={i} className="text-muted-foreground">
                    {p.day}
                    {p.track !== 'both' && `, ${p.track}`}: {p.explanation}
                  </p>
                ))}
                {check.cannot_confirm && <p className="text-muted-foreground">To check: {check.cannot_confirm}</p>}
              </div>
            </li>
          )
        })}
      </ul>
    </section>
  )
}

/** What the check found wrong with one dish. Week-wide problems only show in the list above the table. */
function dishProblems(plan: WeekPlan, day: string, track: Track) {
  return (plan.wish_checks ?? []).flatMap((check) =>
    check.problems
      .filter((p) => p.day === day && (p.track === track || p.track === 'both'))
      .map((p) => ({ wish: check.wish, explanation: p.explanation })),
  )
}

function TrackHeading({ track }: { track: Track }) {
  const { label, icon: Icon, tint } = TRACKS[track]
  return (
    <span className="flex items-center gap-2">
      <span className={cn('flex size-6 items-center justify-center rounded-md ring-1', tint)}>
        <Icon className="size-3.5" aria-hidden />
      </span>
      {label}
    </span>
  )
}

function PlanTable({ plan }: { plan: WeekPlan }) {
  return (
    <div className="overflow-x-auto rounded-xl bg-card ring-1 ring-foreground/10">
      <table className="w-full min-w-[760px] border-collapse text-sm">
        <thead>
          <tr className="border-b bg-muted/40 text-left">
            <th scope="col" className="w-32 px-5 py-3 font-medium text-muted-foreground">
              Day
            </th>
            <th scope="col" className="px-5 py-3 font-medium">
              <TrackHeading track="meat" />
            </th>
            <th scope="col" className="px-5 py-3 font-medium">
              <TrackHeading track="veggie" />
            </th>
          </tr>
        </thead>
        <tbody>
          {plan.days.map((d) => (
            <tr key={d.day} className="border-b align-top last:border-b-0">
              <th scope="row" className="px-5 py-4 text-left font-medium">
                {d.day}
              </th>
              <td className="px-5 py-4">
                <DishCell dish={d.meat} problems={dishProblems(plan, d.day, 'meat')} />
              </td>
              <td className="border-l px-5 py-4">
                <DishCell dish={d.veggie} problems={dishProblems(plan, d.day, 'veggie')} />
              </td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr className="border-t bg-muted/40 align-top">
            <th scope="row" className="px-5 py-4 text-left font-medium">
              Week
            </th>
            <td className="px-5 py-4">
              <TrackTotals dishes={plan.days.map((d) => d.meat)} />
            </td>
            <td className="border-l px-5 py-4">
              <TrackTotals dishes={plan.days.map((d) => d.veggie)} />
            </td>
          </tr>
        </tfoot>
      </table>
    </div>
  )
}

function Stat({ icon: Icon, children, hint }: { icon: LucideIcon; children: React.ReactNode; hint: string }) {
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <span className="flex items-center gap-1 tabular-nums text-muted-foreground">
          <Icon className="size-3.5" aria-hidden />
          {children}
        </span>
      </TooltipTrigger>
      <TooltipContent>{hint}</TooltipContent>
    </Tooltip>
  )
}

function AllergenIcons({ allergens, small = false }: { allergens: Allergen[]; small?: boolean }) {
  if (allergens.length === 0) {
    if (small) return null
    return (
      <Stat icon={ShieldCheck} hint="No gluten, nuts or dairy flagged for these products">
        None flagged
      </Stat>
    )
  }
  return (
    <span className="flex items-center gap-1">
      {allergens.map((a) => {
        const { icon: Icon, label } = ALLERGEN_ICONS[a]
        return (
          <Tooltip key={a}>
            <TooltipTrigger asChild>
              <span
                className={cn(
                  'flex items-center justify-center rounded-md bg-amber-50 text-amber-700 ring-1 ring-amber-200',
                  small ? 'size-5' : 'size-6',
                )}
                aria-label={`Contains ${label.toLowerCase()}`}
              >
                <Icon className={small ? 'size-3' : 'size-3.5'} aria-hidden />
              </span>
            </TooltipTrigger>
            <TooltipContent>Contains {label.toLowerCase()}</TooltipContent>
          </Tooltip>
        )
      })}
    </span>
  )
}

/** Whole grams for normal amounts; one decimal for pinches, so 0.1 g doesn't show as 0 g. */
const formatGrams = (g: number) => (g >= 10 ? String(Math.round(g)) : String(Math.round(g * 10) / 10))

function DishCell({ dish, problems }: { dish: Dish; problems: { wish: string; explanation: string }[] }) {
  const [open, setOpen] = useState(false)
  const origin = [dish.category, dish.area].filter(Boolean).join(' · ')
  const missing = dish.not_in_catalogue ?? []
  return (
    <div>
      <div className="flex gap-3">
        {dish.image && (
          <img
            src={imageUrl(dish.image)}
            alt=""
            loading="lazy"
            className="size-20 shrink-0 rounded-lg bg-muted object-cover ring-1 ring-foreground/10"
          />
        )}
        <div className="min-w-0 flex-1">
          <div className="font-medium leading-snug">{dish.name}</div>
          {(origin || dish.source_url) && (
            <div className="mt-0.5 flex flex-wrap items-center gap-x-2 text-xs text-muted-foreground">
              {origin && <span>{origin}</span>}
              {dish.source_url && (
                <a
                  href={dish.source_url}
                  target="_blank"
                  rel="noreferrer"
                  className="flex items-center gap-0.5 rounded underline-offset-2 outline-none hover:text-foreground hover:underline focus-visible:ring-3 focus-visible:ring-ring/50"
                >
                  Recipe
                  <ExternalLink className="size-3" aria-hidden />
                </a>
              )}
            </div>
          )}
          <p className="mt-1 text-muted-foreground">{dish.description}</p>
        </div>
      </div>
      {problems.map((p, n) => (
        <p
          key={n}
          className="mt-2.5 flex items-start gap-1.5 rounded-lg bg-amber-50 px-2.5 py-1.5 text-xs text-amber-900 ring-1 ring-amber-200"
        >
          <TriangleAlert className="mt-px size-3.5 shrink-0" aria-hidden />
          <span>
            <span className="font-medium">Doesn't fit "{p.wish}".</span> {p.explanation}
          </span>
        </p>
      ))}
      <div className="mt-2.5 flex flex-wrap items-center gap-x-3 gap-y-1.5">
        <Stat icon={Flame} hint="Energy per portion">
          {dish.kcal} kcal
        </Stat>
        <Stat icon={Euro} hint="Ingredient cost per portion">
          {dish.cost_eur.toFixed(2)}
        </Stat>
        <AllergenIcons allergens={dish.allergens} />
        <button
          type="button"
          onClick={() => setOpen((o) => !o)}
          aria-expanded={open}
          className="ml-auto flex items-center gap-1 rounded-md px-1.5 py-0.5 text-xs text-muted-foreground outline-none hover:bg-muted hover:text-foreground focus-visible:ring-3 focus-visible:ring-ring/50"
        >
          {dish.ingredients.length} products
          <ChevronDown className={cn('size-3.5 transition-transform', open && 'rotate-180')} aria-hidden />
        </button>
      </div>
      {open && (
        <div className="mt-2.5 rounded-lg bg-muted/50 text-xs">
          <ul className="divide-y">
            {dish.ingredients.map((i, n) => (
              <li key={`${i.product_id}-${n}`} className="flex items-center gap-2 px-3 py-1.5">
                <span className="w-12 shrink-0 text-right tabular-nums text-muted-foreground">{formatGrams(i.grams)} g</span>
                <span className="min-w-0 flex-1">
                  {i.product_name}
                  {i.match === 'substitute' && i.recipe_ingredient && (
                    <span className="text-muted-foreground"> · for {i.recipe_ingredient.toLowerCase()}</span>
                  )}
                  {i.match === 'side' && (
                    <span className="ml-1.5 rounded bg-sky-50 px-1 py-px text-[10px] text-sky-700 ring-1 ring-sky-200">
                      added side
                    </span>
                  )}
                </span>
                <span className="flex w-16 justify-end">
                  <AllergenIcons allergens={i.allergens} small />
                </span>
                <span className="text-muted-foreground">{i.role}</span>
                <span className="w-14 text-right font-mono text-[11px] text-muted-foreground">#{i.product_id}</span>
              </li>
            ))}
          </ul>
          {missing.length > 0 && (
            <p className="flex items-start gap-1.5 border-t px-3 py-1.5 text-muted-foreground">
              <Info className="mt-px size-3.5 shrink-0" aria-hidden />
              Not in the catalogue, left out: {missing.join(', ').toLowerCase()}
            </p>
          )}
        </div>
      )}
    </div>
  )
}

function TrackTotals({ dishes }: { dishes: Dish[] }) {
  const cost = dishes.reduce((s, d) => s + d.cost_eur, 0)
  const kcal = dishes.map((d) => d.kcal)
  const avg = Math.round(kcal.reduce((s, k) => s + k, 0) / kcal.length)
  const counts = ALLERGENS.map((a) => [a, dishes.filter((d) => d.allergens.includes(a)).length] as const).filter(
    ([, n]) => n > 0,
  )
  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5">
      <Stat icon={Euro} hint="Ingredient cost for one portion of each day's dish">
        {cost.toFixed(2)} total
      </Stat>
      <Stat icon={Flame} hint={`Range ${Math.min(...kcal)}–${Math.max(...kcal)} kcal`}>
        {avg} kcal avg
      </Stat>
      {counts.map(([a, n]) => {
        const { icon: Icon, label } = ALLERGEN_ICONS[a]
        return (
          <Stat key={a} icon={Icon} hint={`${label} in ${n} of ${dishes.length} dishes`}>
            {n}/{dishes.length}
          </Stat>
        )
      })}
    </div>
  )
}

function PlanSkeleton() {
  return (
    <div className="rounded-xl bg-card ring-1 ring-foreground/10" aria-busy="true" aria-label="Planning the week">
      <div className="flex gap-6 border-b px-5 py-3">
        <Skeleton className="h-5 w-16" />
        <Skeleton className="h-5 w-32" />
        <Skeleton className="h-5 w-36" />
      </div>
      {Array.from({ length: 5 }, (_, i) => (
        <div key={i} className="grid grid-cols-[8rem_1fr_1fr] gap-6 border-b px-5 py-5 last:border-b-0">
          <Skeleton className="h-4 w-20" />
          {[0, 1].map((j) => (
            <div key={j} className="space-y-2">
              <Skeleton className="h-4 w-3/4" />
              <Skeleton className="h-3 w-full" />
              <Skeleton className="h-3 w-1/2" />
            </div>
          ))}
        </div>
      ))}
    </div>
  )
}
