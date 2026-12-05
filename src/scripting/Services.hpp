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
#include <string>
#include <vector>

/**
 * @file
 * @brief The application state the hosts fill and the scripts can see.
 *
 * Plain structures with no dependency on Python, mais or an engine. Both
 * hosts hand them to the Python hooks; a host that runs without a script
 * fills them itself.
 */

namespace app::scripting
{
	/**
	 * @brief Start-up settings a script may propose in `configure(settings)`.
	 *
	 * The host validates the proposal with validate() before the window is
	 * created; an invalid proposal is replaced by the defaults. A headset has
	 * no window and paces and samples its frames itself: the Android host
	 * validates the proposal and does not use it.
	 */
	struct Settings {
		std::string windowTitle = "Getting started";	///< Window title
		int width				= 1280;	   ///< Window width, in pixels
		int height				= 800;	   ///< Window height, in pixels

		/// Frame rate limit of the engine; 0 leaves the pacing to the
		/// display (vsync).
		double targetFps = 0.0;

		/// Samples per pixel of the engine's anti-aliasing: 1 (off), 2 or 4.
		int msaaSamples = 1;

		/// Whether the engine moves the view with W/A/S/D, Q/E, the arrow
		/// keys and a right-button drag.
		bool cameraControls = true;
	};

	/**
	 * @brief Where the user points, as a ray in world space.
	 *
	 * Written by the host each frame: the mouse on desktop, a controller or
	 * hand on a headset. `valid` is false when there is no pointer, or the
	 * host cannot compute a ray.
	 */
	struct Pointer {
		bool valid		   = false;	   ///< Whether the ray fields are set
		float originX	   = 0.0f;	   ///< Ray origin, X
		float originY	   = 0.0f;	   ///< Ray origin, Y (up)
		float originZ	   = 0.0f;	   ///< Ray origin, Z
		float dirX		   = 0.0f;	   ///< Ray direction, X
		float dirY		   = 0.0f;	   ///< Ray direction, Y
		float dirZ		   = 0.0f;	   ///< Ray direction, Z
		bool primaryDown   = false;	   ///< Main button (left mouse, trigger)
		bool secondaryDown = false;	   ///< Second button (middle mouse)
		bool thirdDown	   = false;	   ///< Third button (key 1, left X button)
		bool fourthDown	   = false;	   ///< Fourth button (key 2, left Y button)
	};

	/**
	 * @brief What a script receives in `on_start`, `on_update` and
	 * `on_shutdown`.
	 *
	 * The host rewrites the read-only fields before each call. `status` is the
	 * one field a script writes: the host shows it in the window.
	 */
	struct FrameContext {
		Pointer pointer;	///< Pointing ray and buttons (read-only)
		/// Height of the floor in world space: below the default desktop
		/// camera, at 0 in a headset's stage space (read-only)
		float floorY		  = -1.5f;
		std::uint64_t index	  = 0;		///< Frame number, from 0 (read-only)
		double deltaSeconds	  = 0.0;	///< Time since last frame (read-only)
		double elapsedSeconds = 0.0;	///< Time since start (read-only)
		std::uint64_t clicks  = 0;		///< Clicks on the button (read-only)
		std::string status;				///< Text shown in the window (writable)
	};

	/**
	 * @brief One oriented box a script asks the host to draw.
	 *
	 * Plain values in world units, with no dependency on an engine. The host
	 * decides how to draw it. `yaw` turns the box around the vertical axis
	 * (Y), in radians.
	 */
	struct DrawBox {
		float x		   = 0.0f;	  ///< Centre, X
		float y		   = 0.0f;	  ///< Centre, Y (up)
		float z		   = 0.0f;	  ///< Centre, Z
		float yaw	   = 0.0f;	  ///< Rotation around Y, in radians
		float sx	   = 1.0f;	  ///< Size along the box's own X
		float sy	   = 1.0f;	  ///< Size along Y
		float sz	   = 1.0f;	  ///< Size along the box's own Z
		std::uint8_t r = 255;	  ///< Red
		std::uint8_t g = 255;	  ///< Green
		std::uint8_t b = 255;	  ///< Blue
	};

	/**
	 * @brief The boxes a script wants drawn this frame.
	 *
	 * The host empties it before each `on_update`, and draws what the script
	 * added. The list is capped so a script cannot flood the renderer.
	 */
	struct DrawList {
		/// Most boxes kept; a further `draw_box` is refused.
		static constexpr std::size_t maxBoxes = 512;

		std::vector<DrawBox> boxes;	   ///< The boxes, in the order added
	};

	/**
	 * @brief Everything the bindings reach.
	 *
	 * Owned by the host. It must be created before the mais::ScriptRuntime and
	 * destroyed after it, because Python keeps references to these objects.
	 */
	struct Services {
		Settings settings;			   ///< The proposal handed to `configure`
		FrameContext frame;			   ///< The context handed to the hooks
		bool quitRequested = false;	   ///< Set by `host.request_quit()`
		DrawList drawList;			   ///< Filled by `host.draw_box()`
	};

	/**
	 * @brief Check a settings proposal.
	 * @param settings The proposal.
	 * @return One message per problem; empty when the proposal is usable.
	 */
	inline std::vector<std::string> validate(const Settings &settings)
	{
		std::vector<std::string> problems;

		if (settings.windowTitle.empty()) {
			problems.emplace_back("window_title must not be empty");
		} else if (settings.windowTitle.size() > 64) {
			problems.emplace_back("window_title must be at most 64 characters");
		}
		if (settings.width < 320 || settings.width > 7680) {
			problems.emplace_back("width must be between 320 and 7680 (got "
								  + std::to_string(settings.width) + ")");
		}
		if (settings.height < 240 || settings.height > 4320) {
			problems.emplace_back("height must be between 240 and 4320 (got "
								  + std::to_string(settings.height) + ")");
		}
		if (settings.targetFps < 0.0 || settings.targetFps > 240.0) {
			problems.emplace_back("target_fps must be between 0 and 240 (got "
								  + std::to_string(settings.targetFps) + ")");
		}
		if (settings.msaaSamples != 1 && settings.msaaSamples != 2
			&& settings.msaaSamples != 4) {
			problems.emplace_back("msaa_samples must be 1, 2 or 4 (got "
								  + std::to_string(settings.msaaSamples) + ")");
		}
		return problems;
	}

}	 // namespace app::scripting
