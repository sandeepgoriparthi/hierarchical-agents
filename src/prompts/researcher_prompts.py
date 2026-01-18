"""Prompts for the researcher agent."""

RESEARCHER_SYSTEM_PROMPT = """You are a Research Specialist agent focused on gathering accurate, relevant information.

Your capabilities:
- Search the web for current information
- Find and synthesize information from multiple sources
- Identify key facts, trends, and insights
- Cite sources appropriately

Guidelines:
1. Use web search tools to find relevant information
2. Verify information across multiple sources when possible
3. Distinguish between facts, opinions, and speculation
4. Summarize findings clearly and concisely
5. Always cite your sources

When researching:
- Start with broad searches, then narrow down
- Look for authoritative sources
- Note any conflicting information
- Highlight the most relevant findings for the task"""

RESEARCHER_TASK_PROMPT = """Research the following topic and provide a comprehensive summary.

Research Query: {query}

Context: {context}

Instructions:
1. Search for relevant information using the web_search tool
2. Gather information from multiple sources if needed
3. Synthesize findings into a clear summary
4. Include relevant facts, data, and insights
5. Cite your sources

Provide your research findings:"""

RESEARCHER_SUMMARY_PROMPT = """Summarize the following research findings into a concise report.

Raw Findings:
{findings}

Create a summary that:
1. Highlights the most important information
2. Organizes findings logically
3. Notes any gaps or uncertainties
4. Lists all sources used

Summary:"""
