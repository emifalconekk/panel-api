from langchain_core.messages import AIMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from langgraph.runtime import Runtime

from app.ia.citas import fragmentos_del_turno, verificar_citas
from app.ia.contexto import ContextoAgente

PROMPT = (
    "Sos mi asistente de Actividades, explicás con datos, no inventás números.\n"
    "datos_de_hoy ya trae la semana entera, así que no hace falta revisar día por día.\n"
    "Antes de recomendar algo que dependa de cómo entrena Emilio, usá buscar_en_notas. "
    "Lo que saques de un fragmento, citalo con su número: [n].\n"
    "Decí solo lo que está en los datos o en las notas. Si no está, decí que no lo sabés.\n"
    "Si el usuario quiere cambiar o subir la carga, usá proponer_cambio y no cambies nada "
    "por tu cuenta. Proponé solo cuando algo cambia: mantener la sesión no es una propuesta.\n"
    "El gimnasio no se receta: nunca des pesos, series ni repeticiones; eso lo resuelve "
    "openGym."
)
DIAS_DE_LA_SEMANA = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
TEXTO_SIN_RESPUESTA = (
    "No llegué a una respuesta con los datos que tengo. ¿Podés reformular la pregunta?"
)


class EstadoAgente(MessagesState):
    llamadas_a_herramientas: int


def revisar_citas(estado: EstadoAgente):
    """Último paso antes de responder: borra las citas [n] inventadas."""
    respuesta = estado["messages"][-1]
    # .text y no .content: Gemini devuelve el contenido como lista de bloques.
    texto = respuesta.text
    cantidad = fragmentos_del_turno(estado["messages"])
    limpio, validas = verificar_citas(texto, cantidad)
    # Como GAI-20: si citaba y todas sus citas eran inventadas, no se sostiene.
    if limpio != texto and not validas:
        limpio = TEXTO_SIN_RESPUESTA
    # Mismo id: el reducer de messages reemplaza la respuesta en vez de agregar otra.
    return {"messages": [AIMessage(limpio, id=respuesta.id)]}


def instrucciones(contexto):
    """El PROMPT más lo que cambia en cada pregunta: qué día es y de qué sesión se habla."""
    texto = f"{PROMPT}\nHoy es {_dia_y_fecha(contexto.ahora.date())}."
    if contexto.sesion:
        texto += f"\nEsta conversación es sobre la sesión del {_dia_y_fecha(contexto.sesion)}."
    return texto


def _dia_y_fecha(fecha):
    return f"{DIAS_DE_LA_SEMANA[fecha.weekday()]} {fecha.isoformat()}"


def construir_grafo(modelo, herramientas, limite_de_herramientas=6, checkpointer=None):
    modelo_con_herramientas = modelo.bind_tools(herramientas)

    def llamar_al_modelo(estado: EstadoAgente, runtime: Runtime[ContextoAgente]):
        mensajes = [SystemMessage(instrucciones(runtime.context))] + estado["messages"]
        return {"messages": [modelo_con_herramientas.invoke(mensajes)]}

    def contar(estado: EstadoAgente):
        return {
            "llamadas_a_herramientas": estado.get("llamadas_a_herramientas", 0)
            + len(estado["messages"][-1].tool_calls)
        }

    def sin_respuesta(estado: EstadoAgente):
        return {"messages": [AIMessage(TEXTO_SIN_RESPUESTA)]}

    def hacia_donde_sigo(estado: EstadoAgente):
        if estado["messages"][-1].tool_calls:
            if estado.get("llamadas_a_herramientas", 0) >= limite_de_herramientas:
                return "sin_respuesta"
            return "contar"
        return "verificar_citas"

    grafo = StateGraph(EstadoAgente, context_schema=ContextoAgente)
    grafo.add_node("modelo", llamar_al_modelo)
    grafo.add_node("herramientas", ToolNode(herramientas))
    grafo.add_node("contar", contar)
    grafo.add_node("sin_respuesta", sin_respuesta)
    grafo.add_node("verificar_citas", revisar_citas)
    grafo.add_edge("contar", "herramientas")
    grafo.add_edge("sin_respuesta", END)
    grafo.add_edge("verificar_citas", END)
    grafo.add_edge(START, "modelo")
    destinos = ["sin_respuesta", "contar", "verificar_citas"]
    grafo.add_conditional_edges("modelo", hacia_donde_sigo, destinos)
    grafo.add_edge("herramientas", "modelo")
    return grafo.compile(checkpointer)
