import pygame

def draw_text(surface, text, font, color, x, y, align="center"):
    """
    Helper function to draw text on a pygame surface with alignment options.
    """
    text_surface = font.render(text, True, color)
    rect = text_surface.get_rect()
    
    if align == "center":
        rect.center = (x, y)
    elif align == "left":
        rect.topleft = (x, y)
    elif align == "right":
        rect.topright = (x, y)
        
    surface.blit(text_surface, rect)