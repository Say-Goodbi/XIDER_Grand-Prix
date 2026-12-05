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

#pragma once

#include <evan/Engine.hpp>

#include "scripting/Services.hpp"

/**
 * @file
 * @brief The pointing ray of a headset controller, for the scripts.
 */

namespace app::host
{
	/**
	 * @brief Reads the aim ray and the A and B buttons of a controller from
	 * engine events.
	 *
	 * Wraps the event callback guillaume installed, so the UI keeps receiving
	 * every event. Create it after the guillaume application.
	 */
	class HandPointer
	{
		public:
		/**
		 * @brief Start listening to the events of an engine.
		 * @param engine The engine; it must outlive this object.
		 */
		explicit HandPointer(evan::Engine &engine);

		/**
		 * @brief The latest aim ray and the A and B buttons state.
		 * @return A pointer whose `valid` is false until a controller moved.
		 */
		const scripting::Pointer &pointer() const
		{
			return _pointer;
		}

		private:
		scripting::Pointer _pointer;	///< Updated by the event callback
	};

}	 // namespace app::host
