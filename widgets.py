""" Simplistic "GUI Widgets" for a Pygame screen.

    Most widgets receive a 'surface' argument in the constructor.
    This is the pygame surface to which the widget will draw
    itself when its draw() method is called.

    Unless otherwise specified, all rectangles are pygame.Rect
    instances, and all colors are pygame.Color instances.
"""
import sys
import time
import pygame
from pygame import Rect, Color
from vec2d import vec2d

import simpleanimation


class WidgetError(Exception): pass
class LayoutError(WidgetError): pass


class Box(object):
    """ A rectangular box. Has a background color, and can have
        a border of a different color.

        Has a concept of the "internal rect". This is the rect
        inside the border (not including the border itself).
    """
    def __init__(self,
            surface,
            rect,
            bgcolor,
            border_width=0,
            border_color=Color('black')):
        """ rect:
                The (outer) rectangle defining the location and
                size of the box on the surface.
            bgcolor:
                The background color
            border_width:
                Width of the border. If 0, no border is drawn.
                If > 0, the border is drawn inside the bounding
                rect of the widget (so take this into account when
                computing internal space of the box).
            border_color:
                Color of the border.
        """
        self.surface = surface
        self.rect = rect
        self.bgcolor = bgcolor
        self.border_width = border_width
        self.border_color = border_color

        # Internal rectangle
        self.in_rect = Rect(
            self.rect.left + self.border_width,
            self.rect.top + self.border_width,
            self.rect.width - self.border_width * 2,
            self.rect.height - self.border_width * 2)

    def draw(self):
        pygame.draw.rect(self.surface, self.border_color, self.rect)
        pygame.draw.rect(self.surface, self.bgcolor, self.in_rect)

    def get_internal_rect(self):
        """ The internal rect of the box.
        """
        return self.in_rect


class MessageBoard(object):
    """ A rectangular "board" for displaying messages on the
        screen. Uses a Box with text drawn inside.

        The text is a list of lines. It can be retrieved and
        changed with the .text attribute.
    """
    def __init__(self,
            surface,
            rect,
            text,
            padding,
            font=('arial', 20),
            font_color=Color('white'),
            bgcolor=Color('gray25'),
            border_width=0,
            border_color=Color('black')):
        """ rect, bgcolor, border_width, border_color have the
            same meaning as in the Box widget.

            text:
                The initial text of the message board.
            font:
                The font (a name, size tuple) of the message
            font_color:
                The font color
        """
        self.surface = surface
        self.rect = rect
        self.text = text
        self.padding = padding
        self.bgcolor = bgcolor
        self.font = pygame.font.SysFont(*font)
        self.font_color = font_color
        self.border_width = border_width
        # Boards start visible; a Close button can hide them.
        self.visible = True

        self.box = Box(surface, rect, bgcolor, border_width, border_color)

    def draw(self):
        if not self.visible:
            return

        # Draw the surrounding box
        self.box.draw()

        # Internal rectangle where the text is actually drawn -- reuse the
        # box's computed internal rect instead of recomputing it here.
        text_rect = self.box.get_internal_rect()

        x_pos = text_rect.left
        y_pos = text_rect.top

        # Render all the lines of text one below the other
        for line in self.text:
            line_sf = self.font.render(line, True, self.font_color, self.bgcolor)

            # test if we can fit text into the MessageBoard + padding
            if (line_sf.get_width() + x_pos + self.padding > self.rect.right or
                    line_sf.get_height() + y_pos + self.padding > self.rect.bottom):
                raise LayoutError('Cannot fit line "%s" in widget' % line)

            self.surface.blit(line_sf, (x_pos + self.padding, y_pos + self.padding))
            y_pos += line_sf.get_height()


class Button(object):
    """ Employs some of Box to draw a rectangular button,
        has some methods to handle click events.
    """

    (UNCLICKED, CLICKED) = range(2)

    def __init__(self, surface, pos=vec2d(0, 0), btntype="", imgnames=None, text="",
            textcolor=(0, 0, 0), textimg=0, padding=0, attached=None):
        print("In button init method")
        self.surface = surface
        self.pos = pos
        self.btntype = btntype
        self.imgnames = imgnames if imgnames is not None else []
        self.text = text
        self.textcolor = textcolor
        self.textimg = textimg
        self.padding = padding
        self.attached = attached
        self.state = Button.UNCLICKED
        self.toggle = 0

        # load images
        self.imgs = []
        for name in self.imgnames:
            img = pygame.image.load(name).convert_alpha()
            self.imgs.append(img)

        self.imgwidth, self.imgheight = self.imgs[self.toggle].get_size()
        self.rect = Rect(self.pos.x, self.pos.y, self.imgwidth, self.imgheight)
        print("Image dimensions are: %d, %d" % (self.imgwidth, self.imgheight))

        # creates a text label to place in the middle of the button
        font = pygame.font.SysFont("Times New Roman", 25)
        self.textOverlay = font.render(self.text, True, self.textcolor)
        self.textSize = vec2d(font.size(self.text))
        self.textRect = Rect(self.pos.x + self.imgwidth / 2 - self.textSize.x / 2,
                             self.pos.y + self.imgheight / 2 - self.textSize.y / 2, 0, 0)

    def draw(self):
        if self.btntype == "Close":
            self.surface.blit(self.imgs[0], self.rect)
        elif self.btntype == "Toggle":
            self.surface.blit(self.imgs[self.toggle], self.rect)
            if self.toggle == self.textimg:
                self.surface.blit(self.textOverlay, self.textRect)

    def mouse_click_event(self, pos):
        if self.btntype == "Close":
            if self._point_is_inside(vec2d(pos)):
                self.state = Button.CLICKED
                # Actually close the attached widget, if it supports it.
                if self.attached is not None and hasattr(self.attached, "visible"):
                    self.attached.visible = False
        elif self.btntype == "Toggle":
            if self._point_is_inside(vec2d(pos)):
                self.state = not self.state
                self.toggle = int(not self.toggle)
                self.imgwidth, self.imgheight = self.imgs[self.toggle].get_size()
                self.rect = Rect(self.pos.x, self.pos.y, self.imgwidth, self.imgheight)
                self.textRect = Rect(self.pos.x + self.imgwidth / 2 - self.textSize.x / 2,
                                     self.pos.y + self.imgheight / 2 - self.textSize.y / 2, 0, 0)
        elif self.btntype == "Action":
            if self._point_is_inside(vec2d(pos)):
                print("Action")

    def _point_is_inside(self, mpos):
        return (self.rect.x < mpos.x < self.rect.x + self.imgwidth and
                self.rect.y < mpos.y < self.rect.y + self.imgheight)


class Images(object):
    """ allows for unclickable images """
    def __init__(self, surface, image, pos=vec2d(0, 0), imgtype=""):
        self.surface = surface
        self.imgtype = imgtype
        self.img = pygame.image.load(image).convert_alpha()
        self.pos = pos
        self.count = 0
        self.imgwidth, self.imgheight = self.img.get_size()
        print("Image dimensions are: %d, %d" % (self.imgwidth, self.imgheight))
        self.rect = Rect(self.pos.x, self.pos.y, self.imgwidth, self.imgheight)

    def draw(self):
        # rotations didn't work well on diagonals. Could use a smoother method
        # but it's really only to test image draw and pause easier
        if self.imgtype == "Spinner":
            """ spinners make a full rotation every second """
            if self.count == 7:
                self.img = pygame.transform.rotate(self.img, -90)
                self.rect.y += self.imgheight
            elif self.count == 15:
                self.img = pygame.transform.rotate(self.img, -90)
            elif self.count == 22:
                self.img = pygame.transform.rotate(self.img, -90)
                self.rect.x -= self.imgheight
            elif self.count == 30:
                self.img = pygame.transform.rotate(self.img, -90)
                self.count = 0
                self.rect.x += self.imgheight
                self.rect.y -= self.imgheight
            self.count += 1
        self.surface.blit(self.img, self.rect)


class textEntry(object):
    """ allows for reading input from the user """
    def __init__(self, surface, pos=vec2d(0, 0), size=vec2d(200, 50), text="",
            textcolor=(0, 0, 0), padding=0, bgcolor=(255, 255, 255)):
        print("In textEntry init method")
        self.surface = surface
        self.pos = pos
        self.size = size
        self.text = text
        self.textcolor = textcolor
        self.padding = padding
        self.bgcolor = bgcolor
        self.clicked = False
        self.rect = Rect(self.pos.x, self.pos.y, self.size.x, self.size.y)

        # creates a text label to place in the rectangle
        self.font = pygame.font.SysFont("Times New Roman", 25)
        self.textOverlay = self.font.render(self.text, True, self.textcolor)
        self.textSize = vec2d(self.font.size(self.text))
        self.textRect = Rect(self.pos.x, self.pos.y, self.textSize.x, self.textSize.y)

    def key_event(self, event):
        """ Handle a single KEYDOWN event. Driving input from discrete
            key events (instead of polling pygame.key.get_pressed() every
            frame) gives correct, non-repeating character entry.
        """
        if not self.clicked:
            return

        if event.key == pygame.K_BACKSPACE:
            self.text = self.text[:-1]
        elif event.key == pygame.K_TAB:
            self.text += "    "
        else:
            char = event.unicode
            # Only append printable characters that still fit in the box.
            if char and char.isprintable():
                if self.font.size(self.text + char)[0] <= self.size.x:
                    self.text += char

        self.textOverlay = self.font.render(self.text, True, self.textcolor)

    def draw(self):
        pygame.draw.rect(self.surface, self.bgcolor, self.rect)
        self.surface.blit(self.textOverlay, self.textRect)

    def mouse_click_event(self, pos):
        if self._point_is_inside(vec2d(pos)):
            self.clicked = not self.clicked

    def _point_is_inside(self, mpos):
        return (self.pos.x < mpos.x < self.pos.x + self.size.x and
                self.pos.y < mpos.y < self.pos.y + self.size.y)


class movingRect(object):
    def __init__(self, surface, pos=vec2d(0, 0), size=vec2d(20, 20), color=(255, 0, 0),
            speed=vec2d(1, 0), gravity=0):
        """ creates an object that moves around the screen """
        self.surface = surface
        self.surfaceSize = vec2d(self.surface.get_size())
        self.pos = pos
        self.size = size
        self.speed = speed
        self.gravity = gravity
        self.rect = Rect(self.pos.x, self.pos.y, self.size.x, self.size.y)
        self.color = color

    def draw(self):
        if self.pos.x + self.size.x > self.surfaceSize.x or self.pos.x < 0:
            self.speed.x *= -1
        if self.pos.y + self.size.y > self.surfaceSize.y or self.pos.y < 0:
            self.speed.y *= -1
        self.pos.x += self.speed.x
        self.pos.y += self.speed.y
        self.rect = Rect(self.pos.x, self.pos.y, self.size.x, self.size.y)
        pygame.draw.rect(self.surface, self.color, self.rect)


class movingImg(object):
    def __init__(self, surface, image, pos=vec2d(0, 0), speed=vec2d(1, 0), gravity=1):
        self.surface = surface
        self.surfaceSize = vec2d(self.surface.get_size())
        self.image = pygame.image.load(image).convert_alpha()
        self.pos = pos
        self.speed = speed
        self.gravity = gravity
        self.size = vec2d(self.image.get_size())
        self.rect = Rect(self.pos.x, self.pos.y, self.size.x, self.size.y)

    def draw(self):
        if self.pos.x + self.size.x > self.surfaceSize.x or self.pos.x < 0:
            self.speed.x *= -1
        if self.pos.y + self.size.y > self.surfaceSize.y or self.pos.y < 0:
            self.speed.y *= -1
        self.pos.x += self.speed.x
        self.pos.y += self.speed.y
        self.rect = Rect(self.pos.x, self.pos.y, self.size.x, self.size.y)
        self.surface.blit(self.image, self.rect)


class circles(object):
    def __init__(self, surface, pos=vec2d(10, 10), radius=5, bgcolor=(0, 0, 0)):
        """ creates a simple useless circle """
        self.surface = surface
        self.pos = pos
        self.radius = radius
        self.bgcolor = bgcolor

    def draw(self):
        # pygame.draw.circle needs an integer (x, y) center.
        center = (int(self.pos.x), int(self.pos.y))
        pygame.draw.circle(self.surface, self.bgcolor, center, self.radius)
