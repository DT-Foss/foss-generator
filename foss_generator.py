#!/usr/bin/env python3
"""
===============================================================================
FOSS GENERATOR v1.0 - Synthetic Causal Training Data Generator
===============================================================================

Generates high-quality synthetic Chain-of-Thought training data for LLM
fine-tuning. Pure Python, no external dependencies, no API calls.

Part of the Sovereign Causal Graph research project.
Paper: "Sovereign Causal Graph: LLM-Free Scientific Knowledge Extraction"

FEATURES:
- 16 built-in industry domains with real causal mechanisms
- 12 output styles (academic, executive, regulatory, etc.)
- Quality scoring with quantification pattern detection
- Export: JSONL, HuggingFace, CSV
- ~100,000 samples in ~10 seconds on Apple Silicon

USAGE:
    python foss_generator.py --domain pharma --count 10000
    python foss_generator.py --all-domains --count 5000
    python foss_generator.py --custom custom_ontology.json

Author: David Foss
License: MIT
===============================================================================
"""

import json
import random
import hashlib
import argparse
import re
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass, asdict
from collections import defaultdict

# Import expanded domain ontologies v2.0
try:
    from domain_ontologies import DOMAIN_ONTOLOGIES, SUB_DOMAIN_ONTOLOGIES, get_all_mechanisms
    USING_V2_ONTOLOGIES = True
except ImportError:
    # Fallback to inline definitions if module not found
    USING_V2_ONTOLOGIES = False
    SUB_DOMAIN_ONTOLOGIES = {}

# =============================================================================
# EINGEBAUTE DOMAIN-ONTOLOGIES (Fallback if v2 not available)
# =============================================================================

if not USING_V2_ONTOLOGIES:
    DOMAIN_ONTOLOGIES = {
    "pharma": {
        "name": "Pharmaceutical & Life Sciences",
        "description": "Drug development, clinical trials, regulatory compliance",
        "mechanisms": [
            {
                "trigger": "Phase III clinical trial completion",
                "mechanism": "regulatory submission triggers FDA review process with standard 10-month timeline",
                "outcome": "drug approval or complete response letter",
                "quantification": "FDA approval rate: 58% for Phase III candidates",
                "confidence": "high"
            },
            {
                "trigger": "adverse event signal detection",
                "mechanism": "pharmacovigilance system escalates safety concern through SUSAR reporting",
                "outcome": "label modification or market withdrawal",
                "quantification": "median time to action: 45-90 days",
                "confidence": "high"
            },
            {
                "trigger": "patent cliff approaching",
                "mechanism": "generic competition preparation triggers pricing pressure and market share erosion",
                "outcome": "revenue decline in affected product line",
                "quantification": "typical revenue drop: 70-90% within 12 months",
                "confidence": "very_high"
            },
            {
                "trigger": "biomarker validation success",
                "mechanism": "companion diagnostic development enables precision medicine approach",
                "outcome": "improved clinical trial success rate",
                "quantification": "success rate improvement: 2-3x vs non-targeted",
                "confidence": "high"
            },
            {
                "trigger": "manufacturing deviation identified",
                "mechanism": "CAPA process initiates root cause analysis and corrective measures",
                "outcome": "batch release delay or product recall",
                "quantification": "average resolution time: 30-120 days",
                "confidence": "high"
            },
            {
                "trigger": "real-world evidence analysis",
                "mechanism": "post-market surveillance data demonstrates effectiveness in broader population",
                "outcome": "label expansion or indication broadening",
                "quantification": "RWE supports 15-20% of label expansions",
                "confidence": "medium"
            },
            {
                "trigger": "drug-drug interaction discovery",
                "mechanism": "CYP450 enzyme inhibition creates metabolic pathway competition",
                "outcome": "contraindication addition or dosing adjustment requirement",
                "quantification": "affects 5-10% of patient population",
                "confidence": "high"
            },
            {
                "trigger": "supply chain disruption",
                "mechanism": "API shortage triggers production halt and inventory depletion",
                "outcome": "drug shortage notification to FDA",
                "quantification": "average shortage duration: 4-8 months",
                "confidence": "high"
            },
        ]
    },

    "finance": {
        "name": "Financial Services & Risk",
        "description": "Risk management, fraud detection, regulatory compliance",
        "mechanisms": [
            {
                "trigger": "unusual transaction pattern detection",
                "mechanism": "ML model flags anomaly triggering enhanced due diligence review",
                "outcome": "SAR filing or transaction block",
                "quantification": "false positive rate: 95-98%, true fraud catch: 0.1-0.5%",
                "confidence": "high"
            },
            {
                "trigger": "credit rating downgrade",
                "mechanism": "increased default probability triggers portfolio risk recalculation",
                "outcome": "capital reserve requirement increase",
                "quantification": "typical reserve increase: 15-40% per notch",
                "confidence": "very_high"
            },
            {
                "trigger": "interest rate policy change",
                "mechanism": "yield curve shift impacts duration-matched portfolio valuations",
                "outcome": "mark-to-market adjustment",
                "quantification": "1% rate change = 7-10% bond price movement (10yr duration)",
                "confidence": "very_high"
            },
            {
                "trigger": "counterparty credit event",
                "mechanism": "derivative exposure triggers margin call and collateral requirements",
                "outcome": "liquidity stress and potential forced selling",
                "quantification": "margin call timeline: T+1 to T+3",
                "confidence": "high"
            },
            {
                "trigger": "regulatory examination finding",
                "mechanism": "compliance gap triggers remediation plan and enhanced monitoring",
                "outcome": "consent order or monetary penalty",
                "quantification": "average penalty: $1-50M depending on severity",
                "confidence": "high"
            },
            {
                "trigger": "market volatility spike",
                "mechanism": "VaR breach triggers risk limit review and position reduction",
                "outcome": "portfolio deleveraging",
                "quantification": "VIX >30 typically triggers 10-20% position cuts",
                "confidence": "high"
            },
            {
                "trigger": "KYC refresh failure",
                "mechanism": "customer due diligence gap triggers account restriction protocol",
                "outcome": "account limitation or closure",
                "quantification": "compliance window: 30-90 days",
                "confidence": "high"
            },
            {
                "trigger": "model validation failure",
                "mechanism": "backtesting breach triggers model recalibration requirement",
                "outcome": "increased capital buffer or model replacement",
                "quantification": "recalibration typically adds 10-25% to risk weights",
                "confidence": "high"
            },
        ]
    },

    "legal": {
        "name": "Legal & Compliance",
        "description": "Contract analysis, litigation risk, regulatory compliance",
        "mechanisms": [
            {
                "trigger": "material contract breach identified",
                "mechanism": "cure period notification initiates remediation timeline",
                "outcome": "contract termination or damages claim",
                "quantification": "typical cure period: 30-60 days",
                "confidence": "high"
            },
            {
                "trigger": "class action filing",
                "mechanism": "litigation reserve establishment and insurance notification",
                "outcome": "financial statement impact and disclosure requirement",
                "quantification": "average securities class action settlement: $20-50M",
                "confidence": "high"
            },
            {
                "trigger": "regulatory subpoena received",
                "mechanism": "document preservation hold and privilege review process initiated",
                "outcome": "investigation cooperation or enforcement action",
                "quantification": "average investigation duration: 12-36 months",
                "confidence": "high"
            },
            {
                "trigger": "IP infringement claim",
                "mechanism": "validity and infringement analysis triggers licensing negotiation or litigation",
                "outcome": "settlement, license agreement, or injunction",
                "quantification": "patent litigation cost: $2-10M through trial",
                "confidence": "high"
            },
            {
                "trigger": "data breach notification requirement",
                "mechanism": "privacy law triggers mandatory disclosure to affected parties and regulators",
                "outcome": "regulatory investigation and potential class action",
                "quantification": "notification timeline: 72 hours (GDPR) to 60 days (state laws)",
                "confidence": "very_high"
            },
            {
                "trigger": "merger control threshold exceeded",
                "mechanism": "HSR filing requirement triggers regulatory review period",
                "outcome": "deal approval, conditions, or prohibition",
                "quantification": "initial waiting period: 30 days, extended review: 6-12 months",
                "confidence": "very_high"
            },
        ]
    },

    "cybersecurity": {
        "name": "Cybersecurity & IT Risk",
        "description": "Threat detection, incident response, vulnerability management",
        "mechanisms": [
            {
                "trigger": "zero-day vulnerability disclosure",
                "mechanism": "emergency patch cycle initiated with accelerated testing",
                "outcome": "system patching or compensating control implementation",
                "quantification": "critical patch SLA: 24-72 hours",
                "confidence": "very_high"
            },
            {
                "trigger": "anomalous network traffic detected",
                "mechanism": "SIEM correlation triggers SOC investigation workflow",
                "outcome": "incident classification and response activation",
                "quantification": "mean time to detect: 4-24 hours",
                "confidence": "high"
            },
            {
                "trigger": "ransomware encryption initiated",
                "mechanism": "endpoint detection triggers network isolation and backup verification",
                "outcome": "system recovery or ransom negotiation",
                "quantification": "average ransom demand: $500K-5M, downtime: 21 days",
                "confidence": "high"
            },
            {
                "trigger": "phishing campaign success",
                "mechanism": "credential compromise enables lateral movement through network",
                "outcome": "data exfiltration or privilege escalation",
                "quantification": "average dwell time: 200+ days",
                "confidence": "high"
            },
            {
                "trigger": "third-party security assessment failure",
                "mechanism": "vendor risk rating downgrade triggers contract review",
                "outcome": "remediation requirement or vendor replacement",
                "quantification": "typical remediation window: 30-90 days",
                "confidence": "high"
            },
            {
                "trigger": "penetration test critical finding",
                "mechanism": "exploitable vulnerability triggers emergency remediation sprint",
                "outcome": "code fix and security architecture review",
                "quantification": "critical finding SLA: 7-14 days",
                "confidence": "very_high"
            },
        ]
    },

    "supply_chain": {
        "name": "Supply Chain & Logistics",
        "description": "Procurement, inventory, logistics optimization",
        "mechanisms": [
            {
                "trigger": "supplier bankruptcy filing",
                "mechanism": "dual-source activation and safety stock deployment",
                "outcome": "supply continuity or production disruption",
                "quantification": "alternative supplier qualification: 3-6 months",
                "confidence": "high"
            },
            {
                "trigger": "port congestion increase",
                "mechanism": "vessel schedule delays cascade through distribution network",
                "outcome": "inventory stockout or expedited shipping costs",
                "quantification": "each day delay = 1-3% cost increase",
                "confidence": "high"
            },
            {
                "trigger": "demand forecast variance >20%",
                "mechanism": "safety stock recalculation triggers procurement adjustment",
                "outcome": "inventory level optimization or stockout risk",
                "quantification": "forecast accuracy impact: 5% improvement = 10-15% inventory reduction",
                "confidence": "high"
            },
            {
                "trigger": "raw material price spike",
                "mechanism": "cost pass-through mechanism activates contract escalation clause",
                "outcome": "margin compression or price increase to customers",
                "quantification": "typical pass-through lag: 30-90 days",
                "confidence": "high"
            },
            {
                "trigger": "quality non-conformance detected",
                "mechanism": "supplier corrective action request initiates root cause analysis",
                "outcome": "supplier scorecard impact and potential disqualification",
                "quantification": "repeat non-conformance rate threshold: 3%",
                "confidence": "high"
            },
            {
                "trigger": "geopolitical trade restriction",
                "mechanism": "tariff imposition triggers supply chain reconfiguration analysis",
                "outcome": "nearshoring decision or cost absorption",
                "quantification": "tariff impact: 10-25% landed cost increase",
                "confidence": "high"
            },
        ]
    },

    "healthcare": {
        "name": "Healthcare Operations",
        "description": "Patient care, clinical operations, healthcare management",
        "mechanisms": [
            {
                "trigger": "hospital-acquired infection cluster",
                "mechanism": "infection control protocol escalation and contact tracing",
                "outcome": "unit isolation and enhanced surveillance",
                "quantification": "HAI adds $20K-50K per patient episode",
                "confidence": "high"
            },
            {
                "trigger": "readmission rate threshold breach",
                "mechanism": "CMS penalty calculation triggers care coordination improvement",
                "outcome": "Medicare reimbursement reduction",
                "quantification": "penalty up to 3% of base DRG payments",
                "confidence": "very_high"
            },
            {
                "trigger": "staffing ratio non-compliance",
                "mechanism": "mandatory overtime or agency staff deployment",
                "outcome": "increased labor costs and potential quality impact",
                "quantification": "agency staff premium: 50-100% above base rate",
                "confidence": "high"
            },
            {
                "trigger": "EHR system downtime",
                "mechanism": "downtime procedures activated for paper-based documentation",
                "outcome": "documentation backlog and potential safety events",
                "quantification": "recovery backlog: 2-4 hours per hour of downtime",
                "confidence": "high"
            },
            {
                "trigger": "sentinel event occurrence",
                "mechanism": "root cause analysis and Joint Commission reporting requirement",
                "outcome": "process change implementation and regulatory scrutiny",
                "quantification": "RCA completion timeline: 45 days",
                "confidence": "very_high"
            },
        ]
    },

    "manufacturing": {
        "name": "Manufacturing & Operations",
        "description": "Production, quality control, operational efficiency",
        "mechanisms": [
            {
                "trigger": "equipment OEE drop below threshold",
                "mechanism": "predictive maintenance algorithm triggers inspection schedule",
                "outcome": "planned downtime or unplanned failure",
                "quantification": "OEE improvement 1% = $100K-1M annual savings",
                "confidence": "high"
            },
            {
                "trigger": "SPC control limit violation",
                "mechanism": "process adjustment and root cause investigation initiated",
                "outcome": "quality hold or batch disposition decision",
                "quantification": "investigation cycle: 4-24 hours",
                "confidence": "high"
            },
            {
                "trigger": "energy cost spike",
                "mechanism": "demand response program activation shifts production schedule",
                "outcome": "peak load reduction or increased operating cost",
                "quantification": "peak vs off-peak rate differential: 30-50%",
                "confidence": "high"
            },
            {
                "trigger": "workforce absenteeism increase",
                "mechanism": "cross-training activation and overtime scheduling",
                "outcome": "productivity reduction or delivery delay",
                "quantification": "absenteeism >5% triggers contingency plans",
                "confidence": "high"
            },
            {
                "trigger": "customer quality complaint trend",
                "mechanism": "8D problem-solving process initiated with customer communication",
                "outcome": "corrective action and customer relationship impact",
                "quantification": "8D completion target: 30 days",
                "confidence": "high"
            },
        ]
    },

    "energy": {
        "name": "Energy & Utilities",
        "description": "Power generation, grid operations, energy trading",
        "mechanisms": [
            {
                "trigger": "renewable generation intermittency",
                "mechanism": "grid balancing through fast-response gas turbines or storage",
                "outcome": "frequency regulation and price volatility",
                "quantification": "balancing cost: $5-50/MWh",
                "confidence": "high"
            },
            {
                "trigger": "transmission line fault",
                "mechanism": "automatic recloser operation and load transfer",
                "outcome": "service restoration or extended outage",
                "quantification": "SAIDI impact: 10-60 minutes per event",
                "confidence": "high"
            },
            {
                "trigger": "carbon price increase",
                "mechanism": "dispatch order shift favors lower-emission generation",
                "outcome": "fuel mix change and cost pass-through",
                "quantification": "$10/ton CO2 = $5-10/MWh for coal generation",
                "confidence": "high"
            },
            {
                "trigger": "extreme weather forecast",
                "mechanism": "demand forecasting adjustment and reserve margin increase",
                "outcome": "emergency resource procurement or demand response",
                "quantification": "extreme weather can increase demand 20-40%",
                "confidence": "high"
            },
            {
                "trigger": "pipeline capacity constraint",
                "mechanism": "gas nomination curtailment triggers fuel switching",
                "outcome": "alternative fuel cost increase or generation curtailment",
                "quantification": "fuel switching premium: 50-200%",
                "confidence": "high"
            },
        ]
    },

    "insurance": {
        "name": "Insurance & Actuarial",
        "description": "Underwriting, claims, risk modeling",
        "mechanisms": [
            {
                "trigger": "catastrophe event occurrence",
                "mechanism": "claims surge triggers reinsurance recovery and reserve strengthening",
                "outcome": "combined ratio impact and capital call",
                "quantification": "cat event can impact combined ratio 5-20 points",
                "confidence": "very_high"
            },
            {
                "trigger": "mortality experience deviation",
                "mechanism": "actuarial assumption review triggers reserve recalculation",
                "outcome": "reserve strengthening or release",
                "quantification": "1% mortality change = 5-10% reserve impact",
                "confidence": "high"
            },
            {
                "trigger": "fraud indicator pattern match",
                "mechanism": "special investigation unit review and claim hold",
                "outcome": "claim denial or payment with recovery action",
                "quantification": "fraud rate: 5-10% of claims, SIU recovery: 20-40%",
                "confidence": "high"
            },
            {
                "trigger": "regulatory capital ratio breach",
                "mechanism": "risk-based capital action level triggers corrective measures",
                "outcome": "dividend restriction or capital raise requirement",
                "quantification": "RBC ratio <200% triggers regulatory action",
                "confidence": "very_high"
            },
            {
                "trigger": "loss ratio deterioration",
                "mechanism": "rate adequacy review triggers filing for premium increase",
                "outcome": "approved rate change or market share impact",
                "quantification": "rate approval timeline: 30-120 days by state",
                "confidence": "high"
            },
        ]
    },

    "real_estate": {
        "name": "Real Estate & Property",
        "description": "Property valuation, lease management, market analysis",
        "mechanisms": [
            {
                "trigger": "interest rate increase",
                "mechanism": "cap rate expansion reduces property valuations",
                "outcome": "mark-to-market adjustment and refinancing risk",
                "quantification": "100bp rate increase = 5-10% value decline",
                "confidence": "very_high"
            },
            {
                "trigger": "anchor tenant lease expiration",
                "mechanism": "co-tenancy clause activation risk for remaining tenants",
                "outcome": "rent renegotiation or tenant departure cascade",
                "quantification": "anchor tenant loss can trigger 10-30% rent reduction rights",
                "confidence": "high"
            },
            {
                "trigger": "environmental contamination discovery",
                "mechanism": "Phase II assessment and remediation cost estimation",
                "outcome": "transaction delay or price adjustment",
                "quantification": "remediation cost: $50K-5M depending on severity",
                "confidence": "high"
            },
            {
                "trigger": "zoning change approval",
                "mechanism": "highest-and-best-use analysis recalculation",
                "outcome": "property value increase through development potential",
                "quantification": "rezoning can increase value 50-200%",
                "confidence": "high"
            },
            {
                "trigger": "vacancy rate increase above market",
                "mechanism": "lease-up incentive deployment and broker commission increase",
                "outcome": "effective rent reduction and NOI impact",
                "quantification": "each 1% vacancy = 1-2% NOI reduction",
                "confidence": "high"
            },
        ]
    },
}

# =============================================================================
# OUTPUT TEMPLATES (12 Stile)
# =============================================================================

OUTPUT_TEMPLATES = {
    "academic": """**Causal Analysis: {trigger} → {outcome}**

**1. Trigger Identification**
The causal sequence initiates with {trigger}. This represents a well-documented initiating condition in {domain} contexts.

**2. Mechanistic Pathway**
The underlying mechanism is: {mechanism}

This pathway operates through established processes documented in industry literature and regulatory guidance.

**3. Quantitative Evidence**
{quant_block}

**4. Outcome Manifestation**
The terminal effect is {outcome}.

**5. Confidence Assessment**
Based on available evidence, this causal relationship demonstrates {confidence} confidence.

**Summary:** {trigger} → {mechanism} → {outcome}""",

    "executive": """**Executive Summary: {domain} Risk Analysis**

**Key Finding:** {trigger} leads to {outcome}.

**Mechanism:** {mechanism}

**Evidence Quality:** {confidence}
{quant_block}

**Bottom Line:** When {trigger} occurs, expect {outcome}. Confidence: {confidence}.""",

    "bullet": """**Causal Chain Analysis**

**Trigger:** {trigger}
**Outcome:** {outcome}

**Causal Steps:**
• {trigger} initiates the sequence
• {mechanism}
• System responds with cascading effects
• {outcome} manifests as the terminal state

**Evidence:**
{quant_block}
• Confidence: {confidence}""",

    "regulatory": """**Regulatory Impact Assessment**

**Reference:** {hash_id}
**Domain:** {domain}

**Initiating Event:** {trigger}
**Causal Mechanism:** {mechanism}
**Regulatory Outcome:** {outcome}

**Quantitative Basis:**
{quant_block}

**Confidence Level:** {confidence}

**Compliance Note:** This causal relationship has been documented based on regulatory precedent and industry standards.""",

    "risk": """**Risk Factor Analysis**

**Risk Trigger:** {trigger}
**Potential Impact:** {outcome}
**Causal Pathway:** {mechanism}

**Risk Quantification:**
{quant_block}

**Confidence:** {confidence}

**Mitigation Consideration:** Understanding this mechanism enables targeted intervention strategies.""",

    "narrative": """The relationship between {trigger} and {outcome} follows a documented causal pattern in {domain}.

When {trigger} occurs, it activates a specific mechanism: {mechanism}. This is not merely a correlation but an established causal relationship based on {confidence} evidence.

{quant_narrative}

In practical terms: if you observe {trigger}, you should anticipate {outcome}.""",

    "scientific": """**Research Summary: Causal Mechanism Analysis**

**Domain:** {domain}
**Hypothesis:** {trigger} causes {outcome}

**Methodology:** Causal pathway analysis based on documented evidence

**Findings:**
The mechanism "{mechanism}" mediates the relationship between the trigger event and observed outcome.

**Quantitative Results:**
{quant_block}

**Conclusion:** The causal hypothesis is supported with {confidence} confidence.""",

    "practical": """**Practical Analysis: {trigger}**

**What happens:** When {trigger} occurs, it triggers {mechanism}, which ultimately leads to {outcome}.

**Why it matters:** Understanding this causal link allows for prediction and intervention in {domain} operations.

**The evidence:**
{quant_block}

**Confidence level:** {confidence}

**Actionable insight:** Monitor for {trigger} as an early indicator of {outcome}.""",

    "qa": """**Q: What is the causal relationship between {trigger} and {outcome}?**

**A:** {trigger} causes {outcome} through the mechanism of {mechanism}.

**Q: What evidence supports this?**

**A:** This relationship is documented in {domain} literature. {quant_narrative}

**Q: How confident can we be?**

**A:** The confidence level is {confidence}, based on documented evidence and mechanistic understanding.""",

    "stepwise": """**Step-by-Step Causal Analysis**

**Step 1: Trigger Identification**
The causal process begins with {trigger}.

**Step 2: Mechanism Activation**
This trigger activates: {mechanism}

**Step 3: Causal Propagation**
The mechanism propagates through the {domain} system, affecting downstream processes.

**Step 4: Outcome Realization**
This results in: {outcome}

**Step 5: Quantitative Evidence**
{quant_block}

**Step 6: Confidence Assessment**
Causal confidence: {confidence}""",

    "minimal": """**Causal Link:** {trigger} → {outcome}

**Mechanism:** {mechanism}

**Evidence:** {quant_single}

**Confidence:** {confidence}""",

    "comparative": """**Causal Pathway Documentation**

**Domain:** {domain}

| Element | Description |
|---------|-------------|
| Trigger | {trigger} |
| Mechanism | {mechanism} |
| Outcome | {outcome} |
| Evidence | {quant_single} |
| Confidence | {confidence} |

**Assessment:** Established causal relationship with {confidence} confidence.""",
}

PROMPT_TEMPLATES = [
    "Explain the causal link between {trigger} and {outcome} in {domain}.",
    "Describe the mechanism by which {trigger} leads to {outcome}.",
    "Analyze the impact of {trigger} on {outcome} in {domain} contexts.",
    "How does {trigger} result in {outcome}?",
    "Trace the causal pathway from {trigger} to {outcome}.",
    "What is the relationship between {trigger} and {outcome} in {domain}?",
    "Explain why {trigger} causes {outcome}.",
    "In {domain}, describe the chain of events from {trigger} to {outcome}.",
    "Analyze how {trigger} influences {outcome}.",
    "What mechanisms connect {trigger} to {outcome} in {domain}?",
]

# =============================================================================
# QUALITY SCORING
# =============================================================================

class PremiumQualityScorer:
    """Enterprise-grade quality scoring for synthetic data."""

    QUANT_PATTERNS = [
        r'\d+(?:\.\d+)?%',
        r'p\s*[<>=]\s*0?\.\d+',
        r'\$\d+(?:\.\d+)?[BMKT]?',
        r'\d+(?:\.\d+)?x\b',
        r'\d+-\d+%',
        r'\d+(?:\.\d+)?\s*(?:days|months|hours|minutes)',
    ]

    WEAK_WORDS = ['significant', 'substantial', 'considerable', 'various', 'several']
    STRONG_WORDS = ['causes', 'triggers', 'leads to', 'results in', 'mechanism', 'documented']

    def score(self, response: str, has_quant: bool) -> int:
        score = 50  # Base

        # Length
        if len(response) > 400: score += 10
        if len(response) > 800: score += 5

        # Structure
        if '**' in response or '|' in response: score += 10

        # Quantification patterns in response
        quant_count = sum(len(re.findall(p, response)) for p in self.QUANT_PATTERNS)
        score += min(quant_count * 5, 15)

        # Strong causal language
        strong_count = sum(1 for w in self.STRONG_WORDS if w in response.lower())
        score += min(strong_count * 3, 12)

        # Penalty for weak words
        weak_count = sum(1 for w in self.WEAK_WORDS if w in response.lower())
        score -= min(weak_count * 2, 8)

        return max(score, 10)


# =============================================================================
# GENERATOR
# =============================================================================

@dataclass
class SyntheticSample:
    id: str
    prompt: str
    completion: str
    domain: str
    style: str
    score: int
    trigger: str
    outcome: str
    has_quantification: bool


class PremiumSyntheticGenerator:
    """Generates high-quality synthetic training data."""

    def __init__(self, seed: int = 42):
        random.seed(seed)
        self.scorer = PremiumQualityScorer()
        self.sample_counter = 0

    def _format_quantification(self, quant: Optional[str]) -> dict:
        if not quant:
            return {
                'quant_block': "Evidence documented in domain literature.",
                'quant_narrative': "The evidence indicates measurable impact.",
                'quant_single': "Documented impact"
            }
        return {
            'quant_block': f"**Measured Effect:** {quant}",
            'quant_narrative': f"The measured effect is {quant}.",
            'quant_single': quant
        }

    def _generate_sample(self, mech: dict, domain_name: str, style: str) -> SyntheticSample:
        self.sample_counter += 1

        trigger = mech['trigger']
        mechanism = mech['mechanism']
        outcome = mech['outcome']
        quant = mech.get('quantification')
        confidence = mech.get('confidence', 'medium')

        # Generate prompt
        prompt_template = random.choice(PROMPT_TEMPLATES)
        prompt = prompt_template.format(
            trigger=trigger,
            outcome=outcome,
            domain=domain_name
        )

        # Generate response
        template = OUTPUT_TEMPLATES[style]
        quant_fmt = self._format_quantification(quant)
        hash_id = hashlib.md5(f"{trigger}|{outcome}".encode()).hexdigest()[:8].upper()

        completion = template.format(
            trigger=trigger,
            mechanism=mechanism,
            outcome=outcome,
            domain=domain_name,
            confidence=confidence,
            hash_id=hash_id,
            **quant_fmt
        )

        score = self.scorer.score(completion, bool(quant))

        return SyntheticSample(
            id=f"SYN_{self.sample_counter:06d}",
            prompt=prompt,
            completion=completion.strip(),
            domain=domain_name,
            style=style,
            score=score,
            trigger=trigger,
            outcome=outcome,
            has_quantification=bool(quant)
        )

    def generate_domain(self, domain_key: str, count: int) -> List[SyntheticSample]:
        """Generate samples for a single domain."""
        if domain_key not in DOMAIN_ONTOLOGIES:
            raise ValueError(f"Unknown domain: {domain_key}. Available: {list(DOMAIN_ONTOLOGIES.keys())}")

        ontology = DOMAIN_ONTOLOGIES[domain_key]
        domain_name = ontology['name']
        mechanisms = ontology['mechanisms']
        styles = list(OUTPUT_TEMPLATES.keys())

        samples = []

        # Calculate samples per mechanism
        samples_per_mech = max(1, count // len(mechanisms))

        for mech in mechanisms:
            for i in range(samples_per_mech):
                style = styles[i % len(styles)]
                sample = self._generate_sample(mech, domain_name, style)
                samples.append(sample)

                if len(samples) >= count:
                    break
            if len(samples) >= count:
                break

        # Fill remaining with random combinations
        while len(samples) < count:
            mech = random.choice(mechanisms)
            style = random.choice(styles)
            sample = self._generate_sample(mech, domain_name, style)
            samples.append(sample)

        return samples[:count]

    def generate_all_domains(self, count_per_domain: int) -> Dict[str, List[SyntheticSample]]:
        """Generate samples for all domains."""
        results = {}
        for domain_key in DOMAIN_ONTOLOGIES:
            print(f"   Generating {domain_key}...")
            results[domain_key] = self.generate_domain(domain_key, count_per_domain)
        return results

    def generate_from_custom(self, ontology_path: str, count: int) -> List[SyntheticSample]:
        """Generate from custom ontology file."""
        with open(ontology_path, 'r') as f:
            ontology = json.load(f)

        domain_name = ontology.get('domain', 'custom')
        mechanisms = ontology.get('mechanisms', [])
        styles = list(OUTPUT_TEMPLATES.keys())

        samples = []
        samples_per_mech = max(1, count // len(mechanisms)) if mechanisms else count

        for mech in mechanisms:
            # Adapt to different ontology formats
            trigger = mech.get('trigger') or mech.get('cause', 'Unknown trigger')
            mechanism_text = mech.get('mechanism', 'Causal mechanism')
            outcome = mech.get('outcome') or mech.get('effect', 'Unknown outcome')
            quant = mech.get('quantification')
            confidence = mech.get('confidence', 'medium')

            adapted_mech = {
                'trigger': trigger,
                'mechanism': mechanism_text,
                'outcome': outcome,
                'quantification': quant,
                'confidence': confidence
            }

            for i in range(samples_per_mech):
                style = styles[i % len(styles)]
                sample = self._generate_sample(adapted_mech, domain_name, style)
                samples.append(sample)

                if len(samples) >= count:
                    break
            if len(samples) >= count:
                break

        return samples[:count]


# =============================================================================
# EXPORT
# =============================================================================

class PremiumExporter:
    """Export in multiple formats."""

    @staticmethod
    def to_jsonl(samples: List[SyntheticSample], path: str, include_metadata: bool = False):
        with open(path, 'w') as f:
            for s in samples:
                if include_metadata:
                    record = asdict(s)
                else:
                    record = {'prompt': s.prompt, 'completion': s.completion}
                f.write(json.dumps(record) + '\n')

    @staticmethod
    def to_huggingface(samples: List[SyntheticSample], path: str):
        """Export in HuggingFace datasets format."""
        data = {
            'train': [{'text': f"### Instruction:\n{s.prompt}\n\n### Response:\n{s.completion}"}
                     for s in samples]
        }
        with open(path, 'w') as f:
            json.dump(data, f, indent=2)

    @staticmethod
    def to_alpaca(samples: List[SyntheticSample], path: str):
        """Export in Alpaca format."""
        data = [
            {
                'instruction': s.prompt,
                'input': '',
                'output': s.completion
            }
            for s in samples
        ]
        with open(path, 'w') as f:
            json.dump(data, f, indent=2)

    @staticmethod
    def to_csv(samples: List[SyntheticSample], path: str):
        """Export as CSV."""
        import csv
        with open(path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=['id', 'prompt', 'completion', 'domain', 'score'])
            writer.writeheader()
            for s in samples:
                writer.writerow({
                    'id': s.id,
                    'prompt': s.prompt,
                    'completion': s.completion,
                    'domain': s.domain,
                    'score': s.score
                })


# =============================================================================
# CLI
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Sovereign Premium Synthetic Data Generator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Single domain
  python generate_premium_synthetic.py --domain pharma --count 10000

  # All domains
  python generate_premium_synthetic.py --all-domains --count 5000

  # Custom ontology
  python generate_premium_synthetic.py --custom ontologies/my_ontology.json --count 5000

  # List available domains
  python generate_premium_synthetic.py --list-domains

Available Domains: """ + ", ".join(DOMAIN_ONTOLOGIES.keys())
    )

    parser.add_argument('--domain', help='Domain to generate (see --list-domains)')
    parser.add_argument('--all-domains', action='store_true', help='Generate for all domains')
    parser.add_argument('--custom', help='Path to custom ontology JSON')
    parser.add_argument('--count', type=int, default=5000, help='Samples to generate (per domain)')
    parser.add_argument('--output', default='data/premium_synthetic', help='Output path prefix')
    parser.add_argument('--format', choices=['jsonl', 'alpaca', 'huggingface', 'csv', 'all'],
                       default='jsonl', help='Export format')
    parser.add_argument('--top-pct', type=float, default=0.25, help='Keep top N%% after scoring')
    parser.add_argument('--seed', type=int, default=42, help='Random seed')
    parser.add_argument('--list-domains', action='store_true', help='List available domains')

    args = parser.parse_args()

    if args.list_domains:
        print("\nAvailable Domains:")
        print("-" * 60)
        for key, ont in DOMAIN_ONTOLOGIES.items():
            print(f"  {key:15} - {ont['name']}")
            print(f"                   {ont['description']}")
            print(f"                   Mechanisms: {len(ont['mechanisms'])}")
            print()
        return

    print("\n" + "="*60)
    print("  SOVEREIGN PREMIUM SYNTHETIC DATA GENERATOR")
    print("="*60)

    generator = PremiumSyntheticGenerator(seed=args.seed)
    exporter = PremiumExporter()

    all_samples = []

    # Generate
    if args.all_domains:
        print(f"\n[1/3] Generating {args.count} samples per domain...")
        results = generator.generate_all_domains(args.count)
        for domain, samples in results.items():
            all_samples.extend(samples)
    elif args.custom:
        print(f"\n[1/3] Generating {args.count} samples from {args.custom}...")
        all_samples = generator.generate_from_custom(args.custom, args.count)
    elif args.domain:
        print(f"\n[1/3] Generating {args.count} samples for {args.domain}...")
        all_samples = generator.generate_domain(args.domain, args.count)
    else:
        parser.print_help()
        return

    print(f"      Generated {len(all_samples)} samples")

    # Filter by score
    print(f"\n[2/3] Filtering top {args.top_pct*100:.0f}%...")
    all_samples.sort(key=lambda x: x.score, reverse=True)
    cutoff = max(1, int(len(all_samples) * args.top_pct))
    filtered = all_samples[:cutoff]

    scores = [s.score for s in filtered]
    print(f"      Kept {len(filtered)} samples")
    print(f"      Score range: {min(scores)}-{max(scores)} (avg: {sum(scores)/len(scores):.1f})")

    # Export
    print(f"\n[3/3] Exporting...")
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    formats_to_export = ['jsonl', 'alpaca', 'huggingface', 'csv'] if args.format == 'all' else [args.format]

    for fmt in formats_to_export:
        if fmt == 'jsonl':
            path = f"{args.output}.jsonl"
            exporter.to_jsonl(filtered, path)
        elif fmt == 'alpaca':
            path = f"{args.output}_alpaca.json"
            exporter.to_alpaca(filtered, path)
        elif fmt == 'huggingface':
            path = f"{args.output}_hf.json"
            exporter.to_huggingface(filtered, path)
        elif fmt == 'csv':
            path = f"{args.output}.csv"
            exporter.to_csv(filtered, path)
        print(f"      Saved: {path}")

    # Summary
    print("\n" + "="*60)
    print("  GENERATION COMPLETE")
    print("="*60)
    print(f"\n  Total samples: {len(filtered)}")
    print(f"  Domains: {len(set(s.domain for s in filtered))}")
    print(f"  With quantification: {sum(1 for s in filtered if s.has_quantification)}")
    print(f"  Average score: {sum(scores)/len(scores):.1f}")

    # Style distribution
    style_dist = defaultdict(int)
    for s in filtered:
        style_dist[s.style] += 1
    print(f"\n  Style distribution:")
    for style, count in sorted(style_dist.items(), key=lambda x: -x[1])[:5]:
        print(f"    {style}: {count}")

    print()


if __name__ == "__main__":
    main()
