// Moving the camera changes derivatives, but not the world-space target;
// the affine correction maps the centre of the colour texel into its UV2 chart.
vec2 light_chart_cell(vec2 uv, vec2 size, vec2 chart){
	vec2 delta=(floor(uv*size)+.5)/size-uv;
	vec2 dx=dFdx(uv), dy=dFdy(uv);
	float det=dx.x*dy.y-dx.y*dy.x;
	if(abs(det)<1e-12) return chart;
	vec2 ab=vec2(delta.x*dy.y-delta.y*dy.x,dx.x*delta.y-dx.y*delta.x)/det;
	return chart+dFdx(chart)*ab.x+dFdy(chart)*ab.y;
}
// EXR inputs are linear irradiance. Quantize perceived light and retain its chroma.
vec3 direction_light(vec3 e, int mode){
	float y=dot(e,vec3(.2126,.7152,.0722));
	if(y<1e-6) return vec3(0.);
	// A shared exposure curve for both review modes lifts dark reflected light.
	float exposed=1.23*pow(y,.88);
	// A common shoulder bounds radiance on the painted lip beside a live lamp.
	if(exposed>.52) exposed=.52+.17*(1.-exp(-((exposed-.52)/.17)));
	if(mode==0) return e*(exposed/y);
	float p=pow(exposed,1./2.2);
	// More of the seven stops are allocated to the dark-room midtones.
	const float stops[7]=float[](0.24,0.365,0.445,0.493,0.543,0.600,0.720);
	float chosen=stops[0];
	for(int i=1;i<7;i++){
		if(p>=(stops[i-1]+stops[i])*.5) chosen=stops[i];
	}
	return e*(pow(chosen,2.2)/y);
}


