/*
 Copyright (c) 2026 ETIB Corporation

 Permission is hereby granted, free of charge, to any person obtaining a copy of
 this software and associated documentation files (the "Software"), to deal in
 the Software without restriction, including without limitation the rights to
 use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies
 of the Software, and to permit persons to whom the Software is furnished to do
 so, subject to the following conditions:

 The above copyright notice and this permission notice shall be included in all
 copies or substantial portions of the Software.

 THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
 LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
 OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
 SOFTWARE.
 */

#include "HandPointer.hpp"

#include <cmath>
#include <memory>

#include <utility/event/hand_event.hpp>
#include <utility/event/hand_motion_event.hpp>
#include <utility/event/hand_button_event.hpp>

namespace app::host
{
	namespace
	{
		using utility::event::HandEvent;

		/// The right hand points; the left one is ignored.
		bool isPointingHand(const HandEvent &event)
		{
			return event.getHandType() == HandEvent::HandType::Right;
		}

		struct Access: evan::Engine {
			static utility::Engine::Handler &callback(evan::Engine &engine)
			{
				return (engine.*(&Access::getEventCallback))();
			}
		};
	}	 // namespace

	HandPointer::HandPointer(evan::Engine &engine)
	{
		// getEventCallback is protected; reach it through a derived type.
		auto previous = Access::callback(engine);

		engine.setEventCallback(
			[this, previous](std::shared_ptr<utility::event::Event> &event) {
				if (auto motion = std::dynamic_pointer_cast<
						utility::event::HandMotionEvent>(event);
					motion && isPointingHand(*motion)) {
					const auto aim = motion->getAim();
					const auto &p  = aim.getPosition();
					const auto &q  = aim.getOrientation();

					// The aim pose looks down its own -Z axis: rotate
					// (0, 0, -1) by the quaternion.
					const float x = q.x, y = q.y, z = q.z, w = q.w;
					_pointer.valid	 = true;
					_pointer.originX = p.x;
					_pointer.originY = p.y;
					_pointer.originZ = p.z;
					_pointer.dirX	 = -2.0f * (x * z + w * y);
					_pointer.dirY	 = -2.0f * (y * z - w * x);
					_pointer.dirZ	 = -(1.0f - 2.0f * (x * x + y * y));
				} else if (auto button = std::dynamic_pointer_cast<
							   utility::event::HandButtonEvent>(event);
						   button) {
					// evan reports no trigger: A and B stand in for the
					// two clicks. It never sets the hand of a button event,
					// but A and B only exist on the right controller.
					using Button = utility::event::HandButtonEvent::Button;
					if (button->getButton() == Button::A) {
						_pointer.primaryDown = button->isButtonPressed();
					} else if (button->getButton() == Button::B) {
						_pointer.secondaryDown = button->isButtonPressed();
					} else if (button->getButton() == Button::X) {
						_pointer.thirdDown = button->isButtonPressed();
					} else if (button->getButton() == Button::Y) {
						_pointer.fourthDown = button->isButtonPressed();
					}
				}
				if (previous) {
					previous(event);
				}
			});
	}

}	 // namespace app::host
