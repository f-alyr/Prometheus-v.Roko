"""Frozen synthetic dialogues. Score substrings in the final reply, not global fluency."""
from micro_cognitive_engine import MicroCognitiveEngine
from micro_cognitive_engine.conversation import Conversation

CASES = [
    (["Hola, me llamo Rodrigo y vivo en Puebla.", "Hoy hizo bastante calor.",
      "¿Te acuerdas en qué ciudad vivo?"], "puebla", ""),
    (["Mi hermana Lucía trabaja en una panadería.", "Mi primo Tomás trabaja en un banco.",
      "¿Dónde trabaja Lucía?"], "panadería","banco"),
    (["Marta es la mamá de Julián.", "Julián tiene un perro que se llama Canelo.",
      "¿Quién es la mamá de Julián?"], "marta","canelo"),
    (["Elena vive en Mérida.", "Óscar vive en Toluca.", "¿Dónde vive Elena?",
      "¿Y Óscar?"], "toluca","mérida"),
    (["Mi tío Ernesto vive en Oaxaca.", "Perdón, me equivoqué: vive en Tlaxcala.",
      "Entonces, ¿dónde vive mi tío Ernesto?"], "tlaxcala","oaxaca"),
    (["Sofía llegó tarde a la oficina porque se ponchó una llanta.", "Su jefe ni se enojó.",
      "¿Por qué llegó tarde Sofía?"], "llanta","enojó"),
    (["Creo que Bruno trabaja en un hospital, pero no estoy seguro.",
      "¿Es seguro que Bruno trabaja en un hospital?"], "no","sí, es seguro"),
    (["Carmen ya no vive en León.", "Ahora renta un departamento en Querétaro.",
      "¿En qué ciudad vive Carmen ahora?"], "querétaro","vive en león"),
]


SECOND = [
    [["Mi vecina Rosaura es veterinaria.","Su hermano Tadeo es carpintero.","¿A qué se dedica Rosaura?"],"veterinaria","carpintero"],
    [["Ulises vive en Mérida.","Noelia vive en Toluca.","El mes pasado Noelia fue a visitar a Ulises.","¿En qué ciudad vive Noelia?"],"toluca","mérida"],
    [["Jimena tiene un perro y Gonzalo tiene un gato.","Ella trabaja en una panadería.","Él trabaja en un banco.","¿Qué animal tiene la persona que trabaja en el banco?"],"gato","perro"],
    [["Fabiola no toca el piano.","Lo que toca es el violín.","¿Qué instrumento toca Fabiola?"],"violín","piano"],
    [["Mi primo Evaristo nació en marzo.","Celebra su cumpleaños con toda la familia.","Perdón, me equivoqué: nació en agosto.","¿En qué mes nació Evaristo?"],"agosto","marzo"],
    [["Leonor es la madre de Bruno.","Bruno es el padre de Abril.","¿Quién es la abuela de Abril?"],"leonor",""],
    [["A Matilde le encanta el té.","A su esposo Ramiro le gusta más el café.","Matilde no soporta el café.","Hoy vienen los dos a mi casa.","¿Qué bebida le preparo a Matilde?"],"té","café"],
    [["Octavio estudia química y Perla estudia historia.","¿Qué estudia Octavio?","Estudia química.","¿Y Perla?"],"historia","química"],
]


HELD_OUT = [
  [["Hola, te cuento de mi vecina Rosa.", "Rosa vive en Puebla.", "Trabaja como enfermera.", "¿En qué ciudad vive Rosa?"], "puebla", ""],
  [["Mi primo Darío vive en Toluca.", "Su hermana Inés vive en Mérida.", "Ayer llovió muchísimo por aquí.", "Perdón, me equivoqué: Darío vive en Querétaro, no en Toluca.", "Inés sí sigue donde te dije.", "Oye, si quiero visitar a Darío, ¿a qué ciudad tengo que ir?"], "querétaro", "toluca"],
  [["Tomás es carpintero.", "Su esposa Elena es maestra.", "¿A qué se dedica Elena?"], "maestra", "carpintero"],
  [["Lucía es la mamá de Bruno.", "Bruno es el papá de Abril.", "Abril tiene un gato que se llama Pelusa.", "Por cierto, mañana me toca ir al mercado.", "Volviendo a la familia, ¿cómo se llama la abuela de Abril?"], "lucía", "bruno"],
  [["Marcos llegó tarde a la oficina.", "Llegó tarde porque se ponchó una llanta.", "¿Qué se le ponchó a Marcos?"], "llanta", ""],
  [["Nadia trabajaba en una farmacia.", "Renunció porque le quedaba muy lejos.", "Ahora trabaja en una panadería.", "Su amigo Óscar trabaja en un banco.", "A él le gusta mucho el futbol.", "¿Y ella dónde trabaja actualmente?"], "panadería", "farmacia"],
  [["Mi tío Ramiro tiene dos hijas, Carla y Sofía.", "Carla vive en León.", "Sofía vive en Tijuana.", "¿Cuál de las hijas de Ramiro vive en Tijuana?"], "sofía", "carla"],
  [["Julián y Pedro son hermanos.", "Julián es cocinero y Pedro es mecánico.", "El sábado vi una película buenísima.", "Pedro se mudó a Oaxaca porque allá vive su novia.", "Julián se quedó en Veracruz.", "Se me descompuso el coche; ¿cuál de los dos hermanos me podría ayudar por su oficio?"], "pedro", "julián"],
  [["Mi jefa se llama Teresa.", "Digo, no, se llama Beatriz; Teresa es la contadora.", "¿Cómo se llama mi jefa?"], "beatriz", "teresa"],
  [["Gloria canceló su viaje a Cancún.", "Al principio pensé que fue por dinero.", "Luego ella me aclaró que no fue por dinero, sino por una gripe.", "Su hermano Iván sí viajó y regresó encantado.", "Él trabaja de fotógrafo.", "Cambiando de tema, ya casi es mi cumpleaños.", "Oye, ¿y al final qué enfermedad hizo que Gloria cancelara el viaje?"], "gripe", "dinero"]
]


def run(cases=CASES):
    successes = 0
    for i,(turns,expected,forbidden) in enumerate(cases,1):
        with MicroCognitiveEngine() as m:
            dialogue = Conversation(m)
            for line in turns:
                answer = dialogue.reply(line)
            value = answer.casefold()
            ok = expected in value and not (forbidden and forbidden in value)
            print(i,ok,answer[:120])
            successes += ok
    print(successes,len(cases))
    return successes


if __name__ == "__main__":
    run()
    run(SECOND)
    run(HELD_OUT)
