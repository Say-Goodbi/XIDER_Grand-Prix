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

#include <cstddef>
#include <cstdint>
#include <memory>
#include <vector>

#include <evan/Engine.hpp>
#include <utility/graphic/primitive.hpp>

#include "scripting/Services.hpp"

/**
 * @file
 * @brief Draws the boxes a script adds to the draw list.
 *
 * Host code shared by the desktop and Android hosts: it knows evan, so it
 * stays out of src/. The scripts only see the plain DrawList of
 * scripting/Services.hpp.
 */

namespace app::host
{
	/**
	 * @brief Turns a DrawList into evan objects, one object per box.
	 *
	 * Objects are created on demand and kept: a box that is no longer in the
	 * list is scaled to nothing instead of being removed, so a script that
	 * draws a steady number of boxes costs no allocation per frame. The
	 * engine must outlive this object.
	 */
	class DrawListRenderer
	{
		public:
		/**
		 * @brief Create a renderer that draws into an engine.
		 * @param engine The engine; not owned.
		 */
		explicit DrawListRenderer(evan::Engine &engine);

		/**
		 * @brief Remove every object this renderer created.
		 */
		~DrawListRenderer();

		DrawListRenderer(const DrawListRenderer &)			  = delete;
		DrawListRenderer &operator=(const DrawListRenderer &) = delete;

		/**
		 * @brief Draw the boxes of a list this frame.
		 *
		 * Call it once per frame, after the script has filled the list.
		 * @param list The boxes to draw.
		 */
		void update(const scripting::DrawList &list);

		private:
		/// One evan object and the box its vertices were built from. The
		/// shaders have no per-object matrix, so the pose is baked into the
		/// vertices and the mesh is rebuilt when the box changes.
		struct Slot {
			std::shared_ptr<utility::graphic::Primitive> object;
			std::size_t id = 0;
			scripting::DrawBox box;	   ///< What the mesh shows now
		};

		/// Remove the slot's object from the engine, if it has one.
		void release(Slot &slot);

		evan::Engine &_engine;		 ///< The engine drawn into
		std::vector<Slot> _slots;	 ///< Created objects, reused by index
	};

}	 // namespace app::host
