import batFramework as bf
import pygame

class MyStyle(bf.gui.Style):
    def apply(self, w: bf.gui.Widget):

        if isinstance(w,bf.gui.Shape):
            if isinstance(w,bf.gui.Image):
                return
            # Base styling: blue-gray background, white text, rounded edges
            w.set_outline_color((144, 164, 174))  # blue-gray 300
            if not isinstance(w, bf.gui.indicator.ToggleIndicator):
                w.set_color(bf.color.mult(pygame.Color(236, 239, 241),0.9))  # blue-gray 50
            w.set_outline_width(2)
            w.set_border_radius(4)
            w.set_padding(1)

        if isinstance(w,bf.gui.ClickableWidget):
            w.set_unpressed_relief(1)
            w.set_pressed_relief(0)

        if isinstance(w, bf.gui.Label):
            w.set_text_color((33, 33, 33))  # dark text
            w.set_color((0, 0, 0, 0))  # transparent
            w.set_outline_width(0)
            w.set_text_color((84, 110, 122))  # blue-gray 600
            w.set_padding((4,2))

        if isinstance(w, bf.gui.Debugger):
            w.set_color((236, 239, 241))  # blue-gray 50

        if isinstance(w, bf.gui.ToolTip):
            w.set_color((236, 239, 241))  # blue-gray 50
            w.set_outline_color((144, 164, 174))  # blue-gray 300
            w.set_outline_width(2)
            w.set_border_radius(3)
            w.set_padding(4)            

        if isinstance(w, bf.gui.Button) :
            w.set_color((0, 150, 136))  # teal 500
            w.set_outline_color((0, 121, 107))  # teal 700
            w.set_text_color((255, 255, 255))

        if isinstance(w, bf.gui.TextInput):
            w.set_color((255, 255, 255))
            w.set_outline_color((96, 125, 139))  # blue-gray 400
            w.set_text_color((33, 33, 33))
            w.set_padding((6,4))
            w.set_outline_width(2)

        if isinstance(w, (bf.gui.Toggle, bf.gui.RadioButton)):
            w.set_color((207, 216, 220))  # blue-gray 200
            w.set_outline_color((120, 144, 156))  # blue-gray 500
            w.set_text_color((33, 33, 33))
            w.set_spacing(bf.spacing.MAX)


        if isinstance(w, bf.gui.Container):
            w.set_padding(6)


        if isinstance(w, bf.gui.Selector):
            w.set_color((129, 212, 250))  # light blue 200
            w.set_outline_color((2, 136, 209))  # light blue 700
            w.set_text_color((0, 0, 0))
            
            # Set material colors for indicators


            w.set_arrow_color(bf.color.CHARCOAL_SHADE)  # blue 500
            w.left_indicator.set_padding(3).set_arrow_line_width(0)
            w.right_indicator.set_padding(3).set_arrow_line_width(0)


        if isinstance(w, bf.gui.Slider):
            # w.meter.add_constraints(bf.gui.PercentageWidth(0.4))
            # w.handle.add_constraints(bf.gui.MinHeight(10),bf.gui.AspectRatio(1,bf.axis.VERTICAL))
            w.meter.set_clip_children(False)
            w.set_clip_children(False)
            w.set_padding(4)
            w.set_spacing(bf.spacing.MAX)
            w.set_gap(4)
            w.set_alignment(bf.alignment.LEFT)
            w.set_fill_color((0, 150, 136))
            w.meter.set_padding(0).set_relief(0)
            w.meter.content.set_padding(0).set_outline_width(0)
            w.set_color((176, 190, 197))  # blue-gray 100
            w.set_outline_color((84, 110, 122))
            w.set_text_color((33, 33, 33))
            if isinstance(w, bf.gui.scrollingContainer.ScrollBar):
                w.meter.set_color(bf.color.mult((236, 239, 241),0.5))
                # w.meter.set_outline_width(0)
                w.meter.handle.set_border_radius(2)
        if isinstance(w,bf.gui.Shape):
            w.set_shadow_color(bf.color.mult(pygame.Color(w.color),0.5))
