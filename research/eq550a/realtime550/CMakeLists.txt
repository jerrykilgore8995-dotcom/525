cmake_minimum_required(VERSION 3.22)
project(Circuit550Research VERSION 0.1.0 LANGUAGES C CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
add_executable(Circuit550Tone test.cpp)
add_executable(Circuit550BlockGate block_gate.cpp)
option(BUILD_VST3_RESEARCH "Build experimental VST3, not release-qualified" ON)
if(BUILD_VST3_RESEARCH)
 include(FetchContent)
 FetchContent_Declare(JUCE GIT_REPOSITORY https://github.com/juce-framework/JUCE.git GIT_TAG 8.0.6 GIT_SHALLOW TRUE)
 FetchContent_MakeAvailable(JUCE)
 juce_add_plugin(Circuit550Research COMPANY_NAME "Circuit Dynamics Lab"
   PLUGIN_MANUFACTURER_CODE CdLb PLUGIN_CODE T5Eq PRODUCT_NAME "Three Band EQ Research"
   FORMATS VST3 IS_SYNTH FALSE NEEDS_MIDI_INPUT FALSE NEEDS_MIDI_OUTPUT FALSE
   IS_MIDI_EFFECT FALSE COPY_PLUGIN_AFTER_BUILD FALSE VST3_CATEGORIES Fx EQ)
 target_sources(Circuit550Research PRIVATE plugin.cpp)
 target_compile_definitions(Circuit550Research PRIVATE JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0 JUCE_VST3_CAN_REPLACE_VST2=0)
 target_link_libraries(Circuit550Research PRIVATE juce::juce_audio_utils juce::juce_recommended_config_flags)
endif()
