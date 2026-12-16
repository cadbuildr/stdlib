"""An MGN12 rail screwed to a base plate, its carriage on a slider joint, a plate on the carriage."""
from cadbuildr.foundation import show
from cadbuildr.stdlib.examples.motion import rail_slide

show(rail_slide(at=150.0))
