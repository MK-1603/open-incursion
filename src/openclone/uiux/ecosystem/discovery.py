"""UI Discovery Engine for searching components, sections, templates, and animations."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from openclone.uiux.ecosystem.library_registry import UILibraryRegistry
from openclone.uiux.ecosystem.models import UIComponentEntry, UIEntryKind


class UIDiscoveryEngine:
    """Indexes and searches UI components, sections, templates, and animations across registered ecosystems."""

    def __init__(self, registry: UILibraryRegistry):
        self.registry = registry
        self._catalog: Dict[str, UIComponentEntry] = {}
        self._populate_catalog()

    def register_component(self, entry: UIComponentEntry) -> None:
        self._catalog[entry.component_id.lower()] = entry

    def get(self, component_id: str) -> Optional[UIComponentEntry]:
        return self._catalog.get(component_id.lower())

    def search(
        self,
        query: str = "",
        category: Optional[str] = None,
        library_id: Optional[str] = None,
        framework: Optional[str] = None,
        styling: Optional[str] = None,
        entry_kind: Optional[UIEntryKind] = None,
        commercial_safe_only: bool = False,
        animation_tag: Optional[str] = None,
    ) -> List[UIComponentEntry]:
        """Search indexed UI assets by keyword, category, library, framework, styling, or animation."""
        q_tokens = [t.strip().lower() for t in query.split() if t.strip()]
        scored: List[tuple[int, UIComponentEntry]] = []

        for entry in self._catalog.values():
            if library_id and entry.library_id.lower() != library_id.lower():
                continue
            if category and category.lower() not in entry.category.lower():
                continue
            if entry_kind and entry.entry_kind != entry_kind:
                continue
            if commercial_safe_only and not entry.commercial_safe:
                continue
            if framework and not any(framework.lower() in f.lower() for f in entry.frameworks):
                continue
            if styling and not any(styling.lower() in s.lower() for s in entry.styling):
                continue
            if animation_tag and not any(animation_tag.lower() in tag.lower() for tag in entry.animation_tags):
                continue

            if not q_tokens:
                scored.append((1, entry))
                continue

            haystack = " ".join([
                entry.name,
                entry.category,
                entry.description,
                entry.entry_kind.value,
                " ".join(entry.animation_tags),
                " ".join(entry.frameworks),
                " ".join(entry.styling),
            ]).lower()

            match_count = sum(1 for tok in q_tokens if tok in haystack)
            if match_count > 0:
                # Boost exact name or category matches
                bonus = 2 if any(tok in entry.name.lower() for tok in q_tokens) else 0
                scored.append((match_count + bonus, entry))

        scored.sort(key=lambda pair: (-pair[0], pair[1].component_id))
        return [item for _, item in scored]

    def browse_category(
        self,
        category: str,
        framework: Optional[str] = None,
        styling: Optional[str] = None,
    ) -> List[UIComponentEntry]:
        return self.search(category=category, framework=framework, styling=styling)

    def find_sections_and_templates(
        self,
        query: str = "",
        framework: Optional[str] = None,
        styling: Optional[str] = None,
    ) -> List[UIComponentEntry]:
        sections = self.search(query=query, framework=framework, styling=styling, entry_kind=UIEntryKind.SECTION)
        templates = self.search(query=query, framework=framework, styling=styling, entry_kind=UIEntryKind.TEMPLATE)
        admin_blocks = self.search(query=query, framework=framework, styling=styling, entry_kind=UIEntryKind.ADMIN_BLOCK)
        return sections + templates + admin_blocks

    def find_animations_and_effects(
        self,
        query: str = "",
        framework: Optional[str] = None,
    ) -> List[UIComponentEntry]:
        explicit = self.search(query=query, framework=framework, entry_kind=UIEntryKind.ANIMATION)
        tagged = [
            item for item in self.search(query=query, framework=framework)
            if item.animation_tags and item not in explicit
        ]
        return explicit + tagged

    def list_categories(self) -> List[str]:
        return sorted({entry.category for entry in self._catalog.values()})

    def _populate_catalog(self) -> None:
        """Seed verified representative components across Uilora, ForgeUI (.com), Uiverse, and Forge UI (.org)."""
        entries = [
            # --- 1. Uilora ---
            UIComponentEntry(
                component_id="uilora-kinetic-hero",
                library_id="uilora",
                name="Kinetic Spotlight Hero",
                entry_kind=UIEntryKind.SECTION,
                category="hero-sections",
                description="Motion-orchestrated landing hero section with staggered typography reveal and hairline grid.",
                frameworks=["react", "nextjs"],
                styling=["tailwind", "css", "typescript"],
                animation_tags=["stagger-reveal", "spring-physics", "spotlight"],
                dependencies=["tailwindcss", "framer-motion"],
                license_tier="free",
                commercial_safe=True,
                source_url="https://www.uilora.com/",
                cli_target="kinetic-hero",
                preview_markup=(
                    '<section class="w-full border-b border-zinc-800 bg-zinc-950 px-4 py-16 sm:px-6 lg:px-8" aria-label="Hero">'
                    '<div class="w-full space-y-4">'
                    '<h1 class="text-3xl leading-tight font-semibold tracking-tight text-zinc-100">Precision Engineering Interfaces</h1>'
                    '<p class="text-base leading-relaxed text-zinc-400">Deterministic layout craft with tactile transitions.</p>'
                    '<button type="button" class="rounded-md border border-zinc-700 bg-zinc-900 px-4 py-2 text-sm text-zinc-100 focus-visible:ring-2">Explore System</button>'
                    '</div></section>'
                ),
                accessibility_features=["aria-label landmark", "focus-visible keyboard ring", "reduced-motion friendly"],
                estimated_bundle_kb=18.5,
            ),
            UIComponentEntry(
                component_id="uilora-terminal-pricing",
                library_id="uilora",
                name="Terminal Pricing Matrix",
                entry_kind=UIEntryKind.SECTION,
                category="pricing-blocks",
                description="Developer-grade monospace pricing block with interactive billing cadence toggle and tabular numerals.",
                frameworks=["react", "nextjs"],
                styling=["tailwind", "typescript"],
                animation_tags=["layout-transition", "micro-toggle"],
                dependencies=["tailwindcss", "framer-motion"],
                license_tier="free",
                commercial_safe=True,
                source_url="https://www.uilora.com/",
                cli_target="terminal-pricing",
                preview_markup=(
                    '<section class="bg-zinc-950 p-8 text-zinc-100 border border-zinc-800">'
                    '<div class="grid gap-4 md:grid-cols-2 tabular-nums">'
                    '<article class="border border-zinc-800 p-6"><h2 class="font-mono text-sm leading-normal">Core</h2></article>'
                    '<article class="border border-zinc-700 p-6"><h2 class="font-mono text-sm leading-normal">Enterprise</h2></article>'
                    '</div></section>'
                ),
                accessibility_features=["semantic heading hierarchy", "tabular-nums readability"],
                estimated_bundle_kb=14.0,
            ),
            UIComponentEntry(
                component_id="uilora-magnetic-action-card",
                library_id="uilora",
                name="Magnetic Bento Feature Card",
                entry_kind=UIEntryKind.ANIMATION,
                category="cards",
                description="Pointer-reactive border sheen card with subtle spring elevation and zero blur overload.",
                frameworks=["react", "nextjs", "react-native"],
                styling=["tailwind", "typescript"],
                animation_tags=["hover-sheen", "spring-physics", "pointer-tracking"],
                dependencies=["tailwindcss", "framer-motion"],
                license_tier="free",
                commercial_safe=True,
                source_url="https://www.uilora.com/",
                cli_target="magnetic-card",
                preview_markup=(
                    '<article class="border border-zinc-800 bg-zinc-950 p-6 transition-transform duration-150">'
                    '<h3 class="text-base leading-normal font-medium text-zinc-100">Observability Stream</h3>'
                    '<p class="text-sm leading-relaxed text-zinc-400">Real-time event ledger with sub-10ms filtering.</p></article>'
                ),
                accessibility_features=["semantic article container", "prefers-reduced-motion fallback"],
                estimated_bundle_kb=9.5,
            ),
            # --- 2. ForgeUI (.com) ---
            UIComponentEntry(
                component_id="forgeui-com-otp-input",
                library_id="forgeui-com",
                name="Shadcn Input OTP Group",
                entry_kind=UIEntryKind.COMPONENT,
                category="forms-inputs",
                description="Accessible 6-digit one-time verification code input group styled with shadcn/Tailwind conventions.",
                frameworks=["react", "nextjs"],
                styling=["tailwind", "shadcn", "typescript"],
                animation_tags=["caret-blink"],
                dependencies=["tailwindcss", "@radix-ui/react-slot"],
                license_tier="free",
                commercial_safe=True,
                source_url="https://www.forgeui.com/",
                preview_markup=(
                    '<div class="flex gap-2 p-4 bg-zinc-950" role="group" aria-label="Verification code">'
                    '<input aria-label="Digit 1" maxlength="1" class="h-10 w-10 border border-zinc-700 bg-zinc-900 text-center text-zinc-100 focus-visible:ring-2" />'
                    '</div>'
                ),
                accessibility_features=["role=group", "per-slot aria-label", "focus-visible ring", "paste support"],
                estimated_bundle_kb=5.2,
            ),
            UIComponentEntry(
                component_id="forgeui-com-auth-split-section",
                library_id="forgeui-com",
                name="Authentication Split Section",
                entry_kind=UIEntryKind.SECTION,
                category="website-sections",
                description="Responsive sign-in / sign-up split panel built on customizable shadcn form primitives.",
                frameworks=["react", "nextjs"],
                styling=["tailwind", "shadcn", "typescript"],
                animation_tags=[],
                dependencies=["tailwindcss", "clsx"],
                license_tier="free",
                commercial_safe=True,
                source_url="https://www.forgeui.com/",
                preview_markup=(
                    '<main class="grid min-h-screen grid-cols-1 md:grid-cols-2 bg-zinc-950 text-zinc-100">'
                    '<section class="flex flex-col justify-center p-8 md:p-12">'
                    '<form class="space-y-4"><label for="email" class="text-sm leading-normal">Work Email</label>'
                    '<input id="email" type="email" class="w-full border border-zinc-800 bg-zinc-900 p-2" />'
                    '<button type="submit" class="w-full bg-zinc-100 text-zinc-950 py-2 text-sm">Continue</button></form>'
                    '</section></main>'
                ),
                accessibility_features=["associated labels", "semantic main landmark", "keyboard submit"],
                estimated_bundle_kb=6.0,
            ),
            UIComponentEntry(
                component_id="forgeui-com-saas-template",
                library_id="forgeui-com",
                name="Complete SaaS Landing Template",
                entry_kind=UIEntryKind.TEMPLATE,
                category="templates",
                description="Full multi-section SaaS marketing starter with navbar, hero, features, pricing, FAQ, and footer.",
                frameworks=["react", "nextjs"],
                styling=["tailwind", "shadcn", "typescript"],
                animation_tags=["scroll-fade"],
                dependencies=["tailwindcss", "@radix-ui/react-dialog"],
                license_tier="paid_template",
                commercial_safe=True,
                source_url="https://www.forgeui.com/",
                preview_markup=(
                    '<div class="w-full bg-zinc-950 text-zinc-100">'
                    '<nav class="w-full border-b border-zinc-800 px-4 sm:px-6 lg:px-8 py-4 flex justify-between items-center"></nav>'
                    '<main class="w-full px-4 sm:px-6 lg:px-8 py-12 space-y-12"></main></div>'
                ),
                accessibility_features=["header nav landmarks", "responsive grid breakpoints"],
                estimated_bundle_kb=32.0,
            ),
            # --- 3. Uiverse ---
            UIComponentEntry(
                component_id="uiverse-tactile-obsidian-btn",
                library_id="uiverse",
                name="Tactile Obsidian Outline Button",
                entry_kind=UIEntryKind.ANIMATION,
                category="buttons",
                description="Zero-JS pure CSS interactive button with crisp 1px border sweep and micro-depression on :active.",
                frameworks=["html", "css", "react", "nextjs", "vue"],
                styling=["css", "tailwind"],
                animation_tags=["hover-border-sweep", "active-depress", "pure-css"],
                dependencies=[],
                license_tier="free",
                commercial_safe=True,
                source_url="https://uiverse.io/",
                preview_markup=(
                    '<button type="button" class="ui-btn border border-zinc-700 bg-zinc-950 px-4 py-2 text-sm leading-normal text-zinc-100">'
                    'Execute Build</button>'
                ),
                preview_styles=(
                    '.ui-btn { transition: transform 140ms ease, border-color 140ms ease; }\n'
                    '.ui-btn:active { transform: scale(0.985) translateY(1px); }\n'
                    '@media (prefers-reduced-motion: reduce) { .ui-btn { transition: none; } }'
                ),
                accessibility_features=["native button semantics", "zero JS overhead", "reduced-motion media query"],
                estimated_bundle_kb=0.8,
            ),
            UIComponentEntry(
                component_id="uiverse-orbit-spinner",
                library_id="uiverse",
                name="Precision Ring Loader",
                entry_kind=UIEntryKind.COMPONENT,
                category="loaders",
                description="Minimal GPU-composited CSS loading ring using transform rotation without layout thrashing.",
                frameworks=["html", "css", "react", "nextjs"],
                styling=["css"],
                animation_tags=["keyframe-spin", "gpu-composited", "pure-css"],
                dependencies=[],
                license_tier="free",
                commercial_safe=True,
                source_url="https://uiverse.io/",
                preview_markup='<div role="status" aria-label="Loading" class="ui-ring"></div>',
                preview_styles=(
                    '.ui-ring { width: 24px; height: 24px; border: 2px solid #27272a; border-top-color: #fafafa; border-radius: 9999px; '
                    'animation: ui-spin 0.8s linear infinite; }\n'
                    '@keyframes ui-spin { to { transform: rotate(360deg); } }\n'
                    '@media (prefers-reduced-motion: reduce) { .ui-ring { animation-duration: 2s; } }'
                ),
                accessibility_features=["role=status", "aria-label loading state"],
                estimated_bundle_kb=0.5,
            ),
            UIComponentEntry(
                component_id="uiverse-accessible-switch",
                library_id="uiverse",
                name="Hairline Toggle Switch",
                entry_kind=UIEntryKind.COMPONENT,
                category="toggles",
                description="Compact CSS checkbox/switch micro-interaction with smooth knob translate transition.",
                frameworks=["html", "css", "react", "vue"],
                styling=["css", "tailwind"],
                animation_tags=["knob-slide", "micro-interaction", "pure-css"],
                dependencies=[],
                license_tier="free",
                commercial_safe=True,
                source_url="https://uiverse.io/",
                preview_markup=(
                    '<label class="inline-flex items-center gap-2 cursor-pointer">'
                    '<input type="checkbox" role="switch" class="sr-only" />'
                    '<span class="w-9 h-5 rounded-full bg-zinc-800 border border-zinc-700 inline-block"></span></label>'
                ),
                accessibility_features=["native checkbox role=switch", "keyboard toggleable"],
                estimated_bundle_kb=0.7,
            ),
            # --- 4. Forge UI (.org) ---
            UIComponentEntry(
                component_id="forgeui-org-orders-table",
                library_id="forgeui-org",
                name="Orders Data Table Section",
                entry_kind=UIEntryKind.ADMIN_BLOCK,
                category="data-tables",
                description="Full-featured sortable, filterable Next.js/React admin orders table block via shadcn registry.",
                frameworks=["react", "nextjs"],
                styling=["tailwind", "shadcn", "typescript"],
                animation_tags=["row-highlight"],
                dependencies=["@forge-ui-official/core", "react", "tailwindcss"],
                license_tier="free",
                commercial_safe=True,
                source_url="https://www.forgeui.org/",
                cli_target="orders-table-section",
                registry_url="https://www.forgeui.org/r/orders-table-section.json",
                preview_markup=(
                    '<section class="border border-zinc-800 bg-zinc-950 p-6 text-zinc-100" aria-label="Orders Table">'
                    '<div class="overflow-x-auto"><table class="w-full text-sm leading-normal tabular-nums">'
                    '<thead><tr class="border-b border-zinc-800 text-left text-zinc-400"><th class="p-3">Order ID</th><th class="p-3">Status</th></tr></thead>'
                    '<tbody><tr class="border-b border-zinc-900"><td class="p-3 font-mono">#ORD-4021</td><td class="p-3">Fulfilled</td></tr></tbody>'
                    '</table></div></section>'
                ),
                accessibility_features=["semantic table headers", "overflow-x-auto responsive wrapper", "tabular-nums"],
                estimated_bundle_kb=16.5,
            ),
            UIComponentEntry(
                component_id="forgeui-org-agent-workspace",
                library_id="forgeui-org",
                name="AI Agent Admin Workspace",
                entry_kind=UIEntryKind.ADMIN_BLOCK,
                category="agent-workspaces",
                description="Multi-pane operator workspace for streaming agent telemetry, approval gates, and tool logs.",
                frameworks=["react", "nextjs"],
                styling=["tailwind", "shadcn", "typescript"],
                animation_tags=["panel-resize", "stream-indicator"],
                dependencies=["@forge-ui-official/core", "react", "tailwindcss"],
                license_tier="free",
                commercial_safe=True,
                source_url="https://www.forgeui.org/",
                cli_target="agent-workspace-section",
                registry_url="https://www.forgeui.org/r/agent-workspace-section.json",
                preview_markup=(
                    '<main class="grid grid-cols-1 lg:grid-cols-12 gap-4 bg-zinc-950 p-6 text-zinc-100">'
                    '<aside class="lg:col-span-4 border border-zinc-800 p-4">Run Queue</aside>'
                    '<section class="lg:col-span-8 border border-zinc-800 p-4">Execution Stream</section></main>'
                ),
                accessibility_features=["semantic main/aside/section landmarks", "responsive lg 12-col grid"],
                estimated_bundle_kb=22.0,
            ),
        ]
        for entry in entries:
            self.register_component(entry)
