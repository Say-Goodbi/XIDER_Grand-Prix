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

#include "DrawListRenderer.hpp"

#include <algorithm>
#include <array>
#include <cmath>

#include <glm/glm.hpp>
#include <glm/gtc/matrix_transform.hpp>

#include <utility/graphic/color.hpp>
#include <utility/graphic/mesh.hpp>
#include <utility/graphic/position.hpp>
#include <utility/graphic/vertex.hpp>

namespace app::host
{
	namespace
	{
		/// A face of the unit cube: its four corners and how bright it is,
		/// so a box of one colour still shows its shape without lighting.
		struct Face {
			std::array<std::array<float, 3>, 4> corners;
			float brightness;
		};

		constexpr float h = 0.5f;

		// Counter-clockwise seen from outside.
		constexpr std::array<Face, 6> faces = { {
			{ { { { -h, -h, h }, { h, -h, h }, { h, h, h }, { -h, h, h } } },
			  0.85f },	  // +Z
			{ { { { h, -h, -h },
				  { -h, -h, -h },
				  { -h, h, -h },
				  { h, h, -h } } },
			  0.55f },	  // -Z
			{ { { { h, -h, h }, { h, -h, -h }, { h, h, -h }, { h, h, h } } },
			  0.70f },	  // +X
			{ { { { -h, -h, -h },
				  { -h, -h, h },
				  { -h, h, h },
				  { -h, h, -h } } },
			  0.60f },	  // -X
			{ { { { -h, h, h }, { h, h, h }, { h, h, -h }, { -h, h, -h } } },
			  1.00f },	  // +Y
			{ { { { -h, -h, -h },
				  { h, -h, -h },
				  { h, -h, h },
				  { -h, -h, h } } },
			  0.40f },	  // -Y
		} };

		/**
		 * @brief Build a unit cube centred on the origin, in one colour.
		 * @param r Red.
		 * @param g Green.
		 * @param b Blue.
		 * @return The mesh: 24 vertices (flat faces) and 36 indices.
		 */
		utility::graphic::Mesh buildCube(std::uint8_t r, std::uint8_t g,
										 std::uint8_t b)
		{
			utility::graphic::Mesh mesh(
				std::vector<utility::graphic::VertexF> {},
				std::vector<std::uint32_t> {});
			std::uint32_t base = 0;

			for (const Face &face: faces) {
				const auto shade = [&](std::uint8_t channel) {
					return static_cast<std::uint8_t>(std::lround(
						static_cast<float>(channel) * face.brightness));
				};
				const utility::graphic::Color32Bit color(shade(r), shade(g),
														 shade(b), 255);

				for (const auto &corner: face.corners) {
					utility::graphic::VertexF vertex;
					vertex.setPosition(utility::graphic::PositionF(
						corner[0], corner[1], corner[2]));
					vertex.setColor(color);
					mesh.addVertex(vertex);
				}
				for (const std::uint32_t index: { 0u, 1u, 2u, 0u, 2u, 3u }) {
					mesh.addIndex(base + index);
				}
				base += 4;
			}
			return mesh;
		}

		/**
		 * @brief The model matrix of a box: scale, then yaw, then place.
		 * @param box The box.
		 * @return The matrix.
		 */
		glm::mat4 modelMatrix(const scripting::DrawBox &box)
		{
			glm::mat4 model =
				glm::translate(glm::mat4(1.0f), glm::vec3(box.x, box.y, box.z));
			model = glm::rotate(model, box.yaw, glm::vec3(0.0f, 1.0f, 0.0f));
			return glm::scale(model, glm::vec3(box.sx, box.sy, box.sz));
		}
	}	 // namespace

	DrawListRenderer::DrawListRenderer(evan::Engine &engine)
		: _engine(engine)
	{
	}

	DrawListRenderer::~DrawListRenderer()
	{
		for (Slot &slot: _slots) {
			_engine.removeObject(slot.object, slot.id);
		}
	}

	void DrawListRenderer::update(const scripting::DrawList &list)
	{
		for (std::size_t index = 0; index < list.boxes.size(); ++index) {
			const scripting::DrawBox &box = list.boxes[index];

			if (index == _slots.size()) {
				Slot slot;
				slot.object = std::make_shared<utility::graphic::Primitive>(
					std::vector<utility::graphic::Mesh> {
						buildCube(box.r, box.g, box.b) });
				slot.id = _engine.createObject(slot.object);
				slot.r	= box.r;
				slot.g	= box.g;
				slot.b	= box.b;
				_slots.push_back(slot);
			}

			Slot &slot = _slots[index];
			if (slot.id == 0) {
				continue;	 // creation failed; the engine logged it
			}
			if (slot.r != box.r || slot.g != box.g || slot.b != box.b) {
				slot.object = std::make_shared<utility::graphic::Primitive>(
					std::vector<utility::graphic::Mesh> {
						buildCube(box.r, box.g, box.b) });
				_engine.updateObject(slot.object, slot.id);
				slot.r = box.r;
				slot.g = box.g;
				slot.b = box.b;
			}
			_engine.setObjectTransform(slot.id, modelMatrix(box));
		}

		// Boxes no longer in the list shrink to nothing.
		const glm::mat4 hidden = glm::scale(glm::mat4(1.0f), glm::vec3(0.0f));
		for (std::size_t index = list.boxes.size(); index < _slots.size();
			 ++index) {
			if (_slots[index].id != 0) {
				_engine.setObjectTransform(_slots[index].id, hidden);
			}
		}
	}

}	 // namespace app::host
