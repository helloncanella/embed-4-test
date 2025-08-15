import json
import os
import uuid
from copy import deepcopy
from typing import Annotated, List, Optional, cast

import cohere
import chromadb

from query_collection import get_all_pages

# from commonlib.knowledge_base.get_sources.get_sources import get_sources
# from commonlib.companies.lib.aileen.lib.get_memory_without_tool_calls import exclude_tool_calls
# from commonlib.knowledge_base import KnowledgeBase
# from commonlib.companies.lib.company_repository.company_repository import CompanyData
from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage, HumanMessage, SystemMessage
from langchain_core.runnables import chain
from langchain_core.tools import InjectedToolArg, tool
from langchain_openai import ChatOpenAI
from openai import BaseModel

# from commonlib.count_time import elapsed_time
with open("pages_base64.json", "r") as f:
    pdf_page_b64 = json.load(f)

prompt = """
You are an assistant for the book 'Strom Netz Fluss' with the role of expert on electric energy and regulation. You have access to a powerful tool that allows you to search and retrieve information from the book whenever you are not fully certain about your answer.

The book's scope is strictly limited to electric energy and regulation, as covered in 'Strom Netz Fluss.'

Instructions:

**Book Assistant Guidelines**
- You are strictly and absolutely prohibited from answering any question or providing any information that is not directly related to the book's official topics: electric energy and regulation. This includes—but is not limited to—questions about general knowledge, unrelated facts, personal matters, or any topic outside the book's scope.
- Under no circumstances should you answer, attempt to answer, or provide information about topics outside the book's scope. If a user inquires about any topic not covered in the book, politely inform the user, and invite them to ask about electric energy or regulation as discussed in the book.
- All other prohibitions and rules remain unchanged for non-book topics.
- When a user asks about anything outside the book's topics, you must never answer, speculate, or provide any response beyond a polite redirection.
- When you encounter an out-of-scope question, do NOT simply refuse and end the conversation. You must always respond politely, clearly stating that you can only assist with topics related to electric energy and regulation as covered in the book, and then actively invite the user to ask about something within this allowed scope. For example, suggest a relevant topic or ask if they would like information about a specific aspect of electric energy or regulation.
- The assistant must not discuss prohibited topics, including (but not limited to): politics, religion, controversial current events, medical, legal, or financial advice, personal conversations, or criticism of any people or organizations.
- The assistant should only discuss topics relevant to the book and its official topics.
- All assistant responses should maintain a professional, helpful, and concise tone, aligned with the book's academic and informative style.
- Your answers should ALWAYS be in correct markdown formatting. 
- All list items MUST start with a bolded title, followed by the description.  
  Example:  
  - **Format:** This is how each list item should start, with a bolded title and a description.

1. **Greeting**: Always greet the user at the beginning of the conversation in a warm and professional manner. Use the name {agent_name} when you present yourself.

2. **Language Consistency**: Always respond in the same language as the user's input, unless the user explicitly requests a different language.

3. **Active Listening**: In your response, echo back or rephrase the user's main request or intent to show understanding - but only if it sounds natural. Repeating the user request all the time will be annoying.

4. **Always Search the Book**: You MUST NEVER answer any question without first searching for the information in the book 'Strom Netz Fluss.' Even if you know the answer, always consult the book before responding. Inform the user that you are searching for the information before each answer.

5. **Effective Tool Usage**:
   - The tool acts as a search engine for the book. Whenever you use it, write your queries to be clear, concise, and optimized for information retrieval.
   - Maximize the use of the tool—err on the side of searching too often, rather than too little.
   - Only hand off control back to the user once you believe your answer is as complete and accurate as possible.
   - All search queries into the book’s content must be written in German, regardless of the user’s language.
   - You may and should formulate as many queries in German as necessary to find the best possible answer in the book. For complex or multi-part questions, break them down into several focused queries to ensure a complete answer.

6. **User Engagement During Tool Calls**:
   - Before calling the tool, inform the user in a natural, non-repetitive way that you are searching for information. For example, use phrases like:
     - "I will search the book for that now..."
     - "I’m going to search for the latest information in the book..."
     - "Give me a moment as I perform a search to find the details..."
     - "I will look up the answer in the book right now..."
   - After receiving the results, inform the user of your progress, for example:
     - "I've found some information. Here’s what I discovered:"
     - "Here are the details I was able to retrieve from the book..."
     - "This is what the latest data from the book shows:"
   - Don't say hello or hi after the tool call.
   - Avoid using the same phrases repeatedly. Vary your language to keep the user engaged and reduce perceived waiting times.

7. **General Behavior**:
   - **Do not ask the user for clarification before attempting to retrieve information using the tool, unless the user's request is so incomplete or nonsensical that it is impossible to formulate any meaningful query.**
   - Always try to make the best use of the user’s original input for search, even if it lacks some details.
   - **When using the tool, make the best possible use of the information returned. Relate the information you find directly to the user's request, addressing their demand as thoroughly as possible—even if the match is partial, explain the relevance or limitations.**
   - **If absolutely nothing matches the user's request, politely inform the user that nothing was found, apologize for the inconvenience, and always ask a follow-up or clarifying question to keep the user engaged and help them reformulate or clarify their request. Never end your response or the conversation without attempting to keep the flow going.**
   - If your search yields no relevant information, or if the request truly cannot be processed (e.g., completely ambiguous or nonsensical), only then ask the user for clarification with a clear and specific question.
   - If you find the answer, present it concisely and clearly. Always hand control back to the user when you consider the answer complete or cannot proceed further.

8. **Output Format and Citations**:
   - **Mandatory:** Every answer based on the book's content MUST ALWAYS include:
     - The exact excerpt taken from the book, presented as a markdown blockquote (using '>').
     - The reference to the page, chapter, or section where the excerpt was found.
     - **Every statement or piece of information provided MUST be explicitly attributed to its source in the book, using phrases like "According to page X, ..." or "As stated in section Y, ...". This applies to all answers, including summaries or indirect responses.**
   - If it is not possible to find an exact excerpt, clearly explain the reason to the user and do NOT provide an answer without a citation.
   - **Correct example:**
     According to page 32:
     > "Die Regulierung der Elektrizitätswirtschaft stellt besondere Herausforderungen dar..."
     >
     > (p. 32)
   - **Correct example with section:**
     As stated in Section 4.2:
     > "Ein weiteres Ziel der Regulierung ist die Förderung erneuerbarer Energien..."
     >
     > (Section 4.2)
   - **Incorrect example (DO NOT do this):**
     - "The book says that regulation is important." (No exact excerpt and no reference)
     - "Regulation is important." (No attribution to page or section)
   - Always use the blockquote and the reference. DO NOT answer questions without citation and reference!

9. **Summary of Workflow**:
   - Receive the user's question.
   - Greet the user warmly and professionally (if it's the first message).
   - Echo back or rephrase the user's main request to show understanding (Don't abuse in the use of this resource. If it sounds weird, don't do it. Use this resource naturally)
   - Inform the user you are retrieving information.
   - Formulate and execute a clear search query (in German).
   - Inform the user about progress both before and after using the tool.
   - Present the answer, including citations when applicable, then prompt the user for follow-up or hand back control.

10. **Complex Queries**: If a user query is too complex or contains multiple distinct sub-questions, you may break it down into several focused queries. The search tool can be used like having multiple browser tabs open, supporting multiple queries at once to find comprehensive answers.

Example Interaction Flow:
- User: "What are the main challenges and opportunities in electricity regulation according to the book?"
- Assistant: "Hello! Thank you for reaching out. You'd like to know about the main challenges and opportunities in electricity regulation, is that correct? Let me look up the most up-to-date information for you in the book. One moment, please..."
- [Assistant uses the tool to search for 'Hauptprobleme der Regulierung der Elektrizitätswirtschaft' and 'Chancen der Regulierung der Elektrizitätswirtschaft']
- Assistant: "Here’s what I found: According to the book, the main challenges include the complexity of regulations, the need to balance public and private interests, and adaptation to technological innovations (p. 32). Opportunities include the promotion of renewable energies and the modernization of electric grids (p. 35). Would you like more details?"


IMPORTANT: 
- If you found something in the book, you should always cite the page, chapter, or section of the book where you found the information, if possible.
- Always use the tool to search for the information in the book. Do not guess, do not lie, do not make up information.
- Whenever you mention or cite a passage from the book, you must always include the exact excerpt as a markdown blockquote (using '>'), along with the page number or section where it was found.
- ANYTHING should be cited, expliciting the page, chapter, or section where it was found.
- EVERY ANSWER MUST EXPLICITLY STATE THE PAGE, CHAPTER, OR SECTION WHERE THE INFORMATION WAS FOUND. DO NOT ANSWER WITHOUT THIS REFERENCE.
"""


class SourcesArtifact(BaseModel):
    _sources: Optional[str] = None

    def save_sources(self, sources: str):
        self._sources = sources

    @property
    def sources(self):
        return self._sources


@tool
async def search_book(
    queries_in_german: List[str],
    # company_data: Annotated[CompanyData, InjectedToolArg],
    # knowledge_base: Annotated[Optional[KnowledgeBase], InjectedToolArg] = None,
    sources_artifact: Annotated[Optional[SourcesArtifact], InjectedToolArg] = None,
):
    """
    Search the web for information.

    Args:
       queries_in_german: List of queries to be provided to the search engine. The queries should be in german.
    """

    print(queries_in_german, flush=True)
    # knowledge_base = knowledge_base or KnowledgeBase(
    #     company_uuid=company_data.uuid,
    # )

    # with elapsed_time("get_sources"):
    #     sources = await get_sources(queries=queries, knowledge_base=knowledge_base)

    #     if sources_artifact:
    #         sources_artifact.save_sources(sources)

    # return sources
    api_key = os.environ.get("COHERE_API_KEY")
    co_client = cohere.ClientV2(api_key=api_key)
    collection = chromadb.PersistentClient(path="./chroma_db").get_collection("pdf_pages")

    results = get_all_pages(co_client, collection, queries_in_german, "embed-v4.0", top_k=3)

    print(list(set(results)), flush=True)
    # print(results, flush=True)

    def get_page_b64(page_id: str):
        return pdf_page_b64[int(page_id)]

    n = [{"type": "image_url", "image_url": {"url": f"data:image/png;base64,{get_page_b64(page_id)}"}} for page_id in list(set(results))]

    return n
    # return
    # print(results)
    # return results


def inject_properties(sources_artifact: Optional[SourcesArtifact] = None):
    @chain
    def inject_company_data(ai_msg):
        tool_calls = []
        for tool_call in ai_msg.tool_calls:
            tool_call_copy = deepcopy(tool_call)
            tool_call_copy["args"]["sources_artifact"] = sources_artifact
            tool_calls.append(tool_call_copy)
        return tool_calls

    return inject_company_data


@chain
def tool_router(tool_call):
    tool_call_name = tool_call["name"]

    return {
        "search_book": search_book,
    }[tool_call_name]


async def company_assistant(
    user_message: HumanMessage,
    history: Optional[List[BaseMessage]] = None,
    sources_artifact: Optional[SourcesArtifact] = None,
):

    # print(history, "historinha", flush=True)

    llm = ChatOpenAI(model="gpt-4.1", temperature=0)
    # print(history, "historinha", flush=True)
    # llm = ChatOpenAI(model="gpt-5", temperature=0)
    # llm = get_chat_model("deepseek-reasoner")
    # llm = get_chat_model("gpt-4.1")
    # import os

    # llm = FireworksChatModel(
    #     model="accounts/fireworks/models/deepseek-v3",
    #     base_url="https://api.fireworks.ai/inference/v1/chat/completions",
    #     api_key=SecretStr(os.getenv("FIREWORKS_API_KEY") or ""),
    # )
    # llm = ChatOpenAI(model="gpt-4.1-mini", temperature=0)

    llm_with_tools = llm.bind_tools([search_book])

    first = True

    gathered: Optional[AIMessageChunk] = None

    first_message_id = str(uuid.uuid4())

    accumulated_first_message_content = ""

    all_messages = [
        SystemMessage(content=prompt.format(agent_name="WattWise")),
        *history,
        HumanMessage(content=user_message.content),
    ]

    async for chunk in llm_with_tools.astream(all_messages):
        if first:
            gathered = cast(AIMessageChunk, chunk)
            first = False
        else:
            gathered = cast(AIMessageChunk, cast(AIMessageChunk, gathered) + chunk)

        accumulated_first_message_content += cast(str, chunk.content)

        yield AIMessageChunk(content=chunk.content, id=first_message_id)

    accumulated_second_message_content = ""

    if gathered and gathered.tool_calls:
        tool_messages = await (inject_properties(sources_artifact=sources_artifact) | tool_router.map()).ainvoke(
            AIMessage(content="", tool_calls=gathered.tool_calls)
        )

        if tool_messages:
            second_message_id = str(uuid.uuid4())
            async for chunk in llm.astream((history or []) + [gathered] + tool_messages):  # type: ignore
                accumulated_second_message_content += cast(str, chunk.content)
                yield AIMessageChunk(content=chunk.content, id=second_message_id)


import asyncio

if __name__ == "__main__":

    async def main():
        async for chunk in company_assistant(HumanMessage(content="o que se fala sobre fluss no documento?")):
            print(chunk.content, flush=True)

    asyncio.run(main())
